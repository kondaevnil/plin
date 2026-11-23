import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time

from .common import read_json, read_jsonl, stable_hash, write_json, write_jsonl


def _write_task_sources(task, label, root):
    for filename, source in task["sources"][label].items():
        target = (root / filename).resolve()
        if not target.is_relative_to(root):
            raise ValueError("Source path escapes task root")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")


def _pylint_records(tasks, output):
    if not tasks:
        return []
    version = importlib.metadata.version("pylint")
    if version != "4.0.4":
        raise ValueError("Reference reproduction requires pylint==4.0.4")
    environment_hash = stable_hash({
        "python": platform.python_version(),
        "packages": {name: importlib.metadata.version(name) for name in ("pylint", "astroid", "dill", "isort", "mccabe", "platformdirs", "tomlkit")},
    })
    records = []
    for task in tasks:
        annotation = task["annotation"]
        if annotation["reference_analyzer"] != "Pylint":
            continue
        if annotation["rule_id"] != "E1121":
            raise ValueError("Only the frozen E1121 configuration has been verified")
        task_output = output / task["task_id"]
        if task_output.parent != output:
            raise ValueError("Task ID must be a single directory name")
        task_output.mkdir(exist_ok=True)
        for label in ("buggy", "clean"):
            root = Path(tempfile.mkdtemp(prefix=f"{label}-", dir=task_output))
            _write_task_sources(task, label, root)
            options = ["--rcfile=", "--persistent=no", "--disable=all", "--enable=E1121", "--output-format=json", "--score=no"]
            command = [sys.executable, "-m", "pylint", *options, *sorted(task["sources"][label])]
            started = time.monotonic()
            result = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120,
                                    env={**os.environ, "PYTHONPATH": str(root)})
            if result.returncode not in (0, 2):
                raise RuntimeError(f"Pylint failed: {result.returncode}: {result.stderr}")
            findings = json.loads(result.stdout)
            for finding in findings:
                path = Path(finding["path"])
                finding["path"] = path.relative_to(root).as_posix() if path.is_absolute() else path.as_posix()
            artifact = root / "findings.json"
            write_json(artifact, findings)
            write_json(root / "invocation.json", {"stdout": result.stdout, "stderr": result.stderr,
                       "command": command, "exit_code": result.returncode, "seconds": time.monotonic() - started})
            records.append({
                "task_id": task["task_id"], "label": label, "analyzer": "Pylint", "version": version,
                "source_hash": stable_hash(task["sources"][label]), "configuration_hash": stable_hash(options),
                "environment_hash": environment_hash, "command": command, "exit_code": result.returncode,
                "artifact": artifact.relative_to(output).as_posix(), "artifact_hash": stable_hash(findings),
            })
    return records


def codeql_cli_version(cli):
    result = subprocess.run([str(cli), "version"], capture_output=True, text=True, timeout=120)
    match = re.search(r"release (\d+\.\d+(?:\.\d+)?)", result.stdout + result.stderr)
    if result.returncode != 0 or not match:
        raise RuntimeError(f"Cannot determine CodeQL CLI version at {cli}: {result.stdout} {result.stderr}")
    return match.group(1)


def _codeql_records(tasks, output, config):
    if not tasks:
        return []
    if not config or not config.get("cli_path") or not config.get("query_paths"):
        raise ValueError("CodeQL tasks require a configuration with cli_path and query_paths")
    cli = Path(config["cli_path"]).resolve()
    if not cli.exists():
        raise ValueError(f"Configured CodeQL CLI is missing: {cli}")
    queries = {}
    for task in tasks:
        rule = task["annotation"]["rule_id"]
        if rule in queries:
            continue
        path = Path(config["query_paths"][rule]).resolve() if rule in config["query_paths"] else None
        if path is None or not path.exists():
            raise ValueError(f"No pinned query file for rule {rule}; update configs/codeql.json")
        queries[rule] = {"path": path, "hash": stable_hash(path.read_text(encoding="utf-8"))}
    cli_version = codeql_cli_version(cli)
    environment_hash = stable_hash({"cli_version": cli_version, "python": platform.python_version(),
                                    "queries": {rule: {"path": str(item["path"]), "hash": item["hash"]} for rule, item in queries.items()}})
    create_options = ["database", "create", "--language=python", "--overwrite"]
    configuration_hash = stable_hash({"create": create_options, "analyze": ["database", "analyze", "--format=sarif-latest"]})
    records = []
    for task in tasks:
        rule = task["annotation"]["rule_id"]
        query = queries[rule]["path"]
        task_output = output / task["task_id"]
        if task_output.parent != output:
            raise ValueError("Task ID must be a single directory name")
        task_output.mkdir(exist_ok=True)
        for label in ("buggy", "clean"):
            root = Path(tempfile.mkdtemp(prefix=f"{label}-", dir=task_output))
            _write_task_sources(task, label, root)
            database = root / "database"
            artifact = root / "findings.sarif"
            commands = {
                "create": [str(cli), "database", "create", str(database), "--language=python", "--overwrite"],
                "analyze": [str(cli), "database", "analyze", str(database), str(query), "--format=sarif-latest",
                            "--output", str(artifact)],
            }
            timings = {}
            for step, command in commands.items():
                started = time.monotonic()
                result = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=600)
                timings[step] = time.monotonic() - started
                if result.returncode != 0:
                    raise RuntimeError(f"CodeQL {step} failed for {task['task_id']}/{label}: {result.returncode}: {result.stderr[-2000:]}")
            findings = read_json(artifact)
            write_json(root / "invocation.json", {"commands": commands, "exit_code": 0, "seconds": timings,
                       "cli_version": cli_version, "rule": rule, "stderr_tail": result.stderr[-2000:]})
            records.append({
                "task_id": task["task_id"], "label": label, "analyzer": "CodeQL", "version": cli_version,
                "source_hash": stable_hash(task["sources"][label]), "configuration_hash": configuration_hash,
                "environment_hash": environment_hash, "command": commands["analyze"], "exit_code": 0,
                "artifact": artifact.relative_to(output).as_posix(), "artifact_hash": stable_hash(findings),
            })
    return records


def reproduce_analyzers(tasks, output_dir, codeql_config=None, jobs=1):
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    analyzers = {task["annotation"]["reference_analyzer"] for task in tasks}
    unsupported = analyzers - {"Pylint", "CodeQL"}
    if unsupported:
        raise ValueError(f"No reproduction support for analyzers: {sorted(unsupported)}")
    records = _analyzers_for([task for task in tasks if task["annotation"]["reference_analyzer"] == "Pylint"],
                             [task for task in tasks if task["annotation"]["reference_analyzer"] == "CodeQL"],
                             output, codeql_config, jobs)
    if not records:
        raise ValueError("No analyzer tasks supplied")
    write_jsonl(output / "analyzers.jsonl", records)
    return records


def _analyzers_for(pylint_tasks, codeql_tasks, output, codeql_config, jobs):
    from concurrent.futures import ThreadPoolExecutor

    def pylint_one(task):
        return _pylint_records([task], output)

    def codeql_one(task):
        return _codeql_records([task], output, codeql_config)

    records = []
    workers = max(1, jobs)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        if pylint_tasks:
            records.extend(record for chunk in pool.map(pylint_one, pylint_tasks) for record in chunk)
        if codeql_tasks:
            records.extend(record for chunk in pool.map(codeql_one, codeql_tasks) for record in chunk)
    return records


def reproduce_pylint(tasks, output_dir):
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    records = _pylint_records(tasks, output)
    if not records:
        raise ValueError("No supported Pylint tasks supplied")
    write_jsonl(output / "analyzers.jsonl", records)
    return records


def main():
    parser = argparse.ArgumentParser(description="Reproduce pinned analyzer findings for candidate tasks.")
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--config", help="CodeQL configuration JSON with cli_path and query_paths")
    parser.add_argument("--jobs", type=int, default=1, help="Parallel analyzer invocations")
    args = parser.parse_args()
    records = reproduce_analyzers(read_jsonl(args.tasks), args.output_dir,
                                  read_json(args.config) if args.config else None, args.jobs)
    print(json.dumps({"analyzer_records": len(records), "output_dir": args.output_dir}))


if __name__ == "__main__":
    main()
