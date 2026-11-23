import argparse
import importlib.metadata
import platform
from pathlib import Path
import subprocess
import sys

from .common import read_json, read_jsonl, stable_hash, write_json


def main():
    parser = argparse.ArgumentParser(description="Run the candidate-only offline smoke pipeline.")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=Path("experiment/configs/smoke.json"))
    parser.add_argument("--models", type=Path, default=Path("experiment/configs/models.json"))
    parser.add_argument("--prompt", type=Path, default=Path("experiment/prompts/review_v1.txt"))
    parser.add_argument("--codeql-config", type=Path, default=Path("experiment/configs/codeql.json"))
    parser.add_argument("--reviews", type=Path, help="Independent source-review records used by validation")
    parser.add_argument("--from", dest="from_module", default="generate", choices=("generate", "serialize", "witness", "reference", "validate", "run", "mechanical_review", "score", "analyze", "report"),
                        help="Skip leading stages; assumes their artifacts already exist in the output directory")
    args = parser.parse_args()
    stage = read_json(args.config)["stage"]
    if stage not in ("smoke", "pilot"):
        parser.error("Only smoke and pilot stages are implemented; main requires additional independent lineages.")
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    tasks, rendered, validation, requests, adjudications, scored, analysis, report = [
        output / name for name in (
            "tasks.jsonl", "rendered.jsonl", "validation.jsonl", "requests.jsonl",
            "adjudications.jsonl", "scored.jsonl", "analysis.json", "report.md",
        )
    ]
    commands = [
        ("generate", "--config", args.config, "--output", tasks),
        ("serialize", "--config", args.config, "--tasks", tasks, "--output", rendered),
        ("witness", "--tasks", tasks, "--output", output / "witnesses.jsonl"),
        ("reference", "--tasks", tasks, "--output-dir", output / "reference",
         "--config", args.codeql_config, "--jobs", "4"),
        ("validate", "--config", args.config, "--tasks", tasks, "--rendered", rendered,
         "--witnesses", output / "witnesses.jsonl",
         "--analyzers", output / "reference/analyzers.jsonl", "--output", validation),
        ("run", "--mode", "mock", "--rendered", rendered, "--validation", validation,
         "--models", args.models, "--prompt", args.prompt, "--output", requests),
        ("mechanical_review", "--requests", requests, "--tasks", tasks,
         "--output", adjudications),
        ("score", "--requests", requests, "--adjudications", adjudications,
         "--expected", str(requests) + ".expected.jsonl",
         "--output", scored, "--review-queue", output / "review_queue.jsonl"),
        ("analyze", "--scored", scored, "--output", analysis),
        ("report", "--analysis", analysis, "--tasks", tasks, "--rendered", rendered,
         "--validation", validation, "--output", report),
    ]
    if args.reviews:
        validation_stage = next(i for i, command in enumerate(commands) if command[0] == "validate")
        commands[validation_stage] += ("--reviews", args.reviews)
    start = next(i for i, command in enumerate(commands) if command[0] == args.from_module)
    for module, *arguments in commands[start:]:
        subprocess.run([sys.executable, "-m", f"experiment.src.{module}", *map(str, arguments)], check=True)
    sources = {str(path): stable_hash(path.read_text()) for path in sorted(Path("experiment").rglob("*.py"))}
    revision = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    accepted = read_jsonl(validation)
    write_json(output / "manifest.json", {
        "mode": "mock", "research_status": f"{stage}_offline",
        "accepted_tasks": sum(row["accepted"] for row in accepted),
        "total_tasks": len(accepted),
        "python": platform.python_version(), "platform": platform.platform(),
        "git_revision": revision.stdout.strip() if revision.returncode == 0 else None,
        "container_digest": None, "source_hashes": sources,
        "dependencies": {name: importlib.metadata.version(name) for name in ("tiktoken", "regex", "requests", "pylint", "astroid")},
        "lock_hash": stable_hash(Path("requirements.lock").read_text()),
        "config": read_json(args.config), "models_hash": stable_hash(read_json(args.models)),
        "codeql_config_hash": stable_hash(read_json(args.codeql_config)),
        "prompt_hash": stable_hash(args.prompt.read_text()),
        "artifact_hashes": {path.name: stable_hash(path.read_text()) for path in (
            tasks, rendered, output / "witnesses.jsonl", validation, requests, adjudications, scored, analysis, report,
        )},
        "request_manifest_hash": stable_hash(read_jsonl(str(requests) + ".expected.jsonl")),
        "analyzer_manifest_hash": stable_hash(read_jsonl(output / "reference/analyzers.jsonl")),
    })
    print(report)


if __name__ == "__main__":
    main()
