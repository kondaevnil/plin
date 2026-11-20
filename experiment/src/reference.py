import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

from .common import read_jsonl, stable_hash, write_json, write_jsonl


def reproduce_pylint(tasks, output_dir):
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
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
        rule = annotation["rule_id"]
        if rule not in {"E1121", "E1120", "E1101"}:
            raise ValueError("Unsupported Pylint reference rule")
        task_output = output / task["task_id"]
        if task_output.parent != output:
            raise ValueError("Task ID must be a single directory name")
        task_output.mkdir(exist_ok=True)
        for label in ("buggy", "clean"):
            root = Path(tempfile.mkdtemp(prefix=f"{label}-", dir=task_output))
            for filename, source in task["sources"][label].items():
                target = (root / filename).resolve()
                if not target.is_relative_to(root):
                    raise ValueError("Source path escapes task root")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(source, encoding="utf-8")
            options = ["--rcfile=", "--persistent=no", "--disable=all", f"--enable={rule}", "--output-format=json", "--score=no"]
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
    if not records:
        raise ValueError("No supported Pylint tasks supplied")
    write_jsonl(output / "analyzers.jsonl", records)
    return records


def main():
    parser = argparse.ArgumentParser(description="Reproduce the pinned cross-module Pylint smoke baseline.")
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    records = reproduce_pylint(read_jsonl(args.tasks), args.output_dir)
    print(json.dumps({"analyzer_records": len(records), "output_dir": args.output_dir}))


if __name__ == "__main__":
    main()
