import argparse
import importlib.metadata
import platform
import shutil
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
    parser.add_argument("--tasks", type=Path, help="Previously imported tasks.jsonl")
    parser.add_argument("--mode", choices=("mock", "live"), default="mock")
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--analyzers", type=Path)
    parser.add_argument("--report-only", action="store_true", help="Rescore saved requests after human review")
    args = parser.parse_args()
    if read_json(args.config)["stage"] != "smoke":
        parser.error("Only smoke candidates are implemented; pilot/main require verified independent templates.")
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
        ("reference", "--tasks", tasks, "--output-dir", output / "reference"),
        ("validate", "--config", args.config, "--tasks", tasks, "--rendered", rendered,
         "--analyzers", output / "reference/analyzers.jsonl", "--output", validation),
        ("run", "--mode", args.mode, "--rendered", rendered, "--validation", validation,
         "--models", args.models, "--prompt", args.prompt, "--output", requests),
        ("score", "--requests", requests, "--adjudications", adjudications,
         "--expected", str(requests) + ".expected.jsonl",
         "--output", scored, "--review-queue", output / "review_queue.jsonl"),
        ("analyze", "--scored", scored, "--output", analysis),
        ("report", "--analysis", analysis, "--tasks", tasks, "--rendered", rendered,
         "--validation", validation, "--output", report),
    ]
    if args.tasks:
        if args.tasks.resolve() != tasks.resolve():
            shutil.copyfile(args.tasks, tasks)
        commands = commands[1:]
    if args.analyzers:
        commands = [command for command in commands if command[0] != "reference"]
        validation_command = next(command for command in commands if command[0] == "validate")
        values = list(validation_command)
        values[values.index("--analyzers") + 1] = args.analyzers
        commands[commands.index(validation_command)] = tuple(values)
    if args.reviews:
        commands = [(*command, "--reviews", args.reviews) if command[0] == "validate" else command for command in commands]
    if args.report_only:
        commands = [command for command in commands if command[0] in {"score", "analyze", "report"}]
    if not adjudications.exists():
        adjudications.touch()
    for module, *arguments in commands:
        subprocess.run([sys.executable, "-m", f"experiment.src.{module}", *map(str, arguments)], check=True)
    sources = {str(path): stable_hash(path.read_text()) for path in sorted(Path("experiment").rglob("*.py"))}
    revision = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    write_json(output / "manifest.json", {
        "mode": args.mode, "research_status": "see_validation",
        "python": platform.python_version(), "platform": platform.platform(),
        "git_revision": revision.stdout.strip() if revision.returncode == 0 else None,
        "container_digest": None, "source_hashes": sources,
        "dependencies": {name: importlib.metadata.version(name) for name in ("tiktoken", "regex", "requests", "pylint", "astroid")},
        "lock_hash": stable_hash(Path("requirements.lock").read_text()),
        "config": read_json(args.config), "models_hash": stable_hash(read_json(args.models)),
        "prompt_hash": stable_hash(args.prompt.read_text()),
        "artifact_hashes": {path.name: stable_hash(path.read_text()) for path in (
            tasks, rendered, validation, requests, adjudications, scored, analysis, report,
        )},
        "request_manifest_hash": stable_hash(read_jsonl(str(requests) + ".expected.jsonl")),
        "analyzer_manifest_hash": stable_hash(read_jsonl(args.analyzers or output / "reference/analyzers.jsonl")),
    })
    rows = read_jsonl(requests)
    counts = [
        ("Successful transport", sum(row["transport_status"] == "ok" for row in rows)),
        ("Transport errors", sum(row["transport_status"] == "error" for row in rows)),
        ("Invalid output", sum(row["parse_status"] == "invalid" for row in rows)),
    ]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="640" height="220" viewBox="0 0 640 220">',
           '<rect width="640" height="220" fill="white"/>',
           '<text x="20" y="30" font-size="18">Request attempts — operational statistics</text>']
    for index, (label, count) in enumerate(counts):
        y = 65 + index * 45
        width = 340 * count / max(1, len(rows))
        svg.extend([f'<text x="20" y="{y + 17}" font-size="14">{label}</text>',
                    f'<rect x="200" y="{y}" width="{width}" height="25" fill="#3569b0"/>',
                    f'<text x="{210 + width}" y="{y + 17}" font-size="14">{count}</text>'])
    svg.append("</svg>")
    (output / "statistics.svg").write_text("\n".join(svg), encoding="utf-8")
    print(report)
    print(output / "statistics.svg")


if __name__ == "__main__":
    main()
