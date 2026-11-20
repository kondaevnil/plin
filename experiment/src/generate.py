import argparse
import ast
from pathlib import Path

from experiment.src.common import read_json, stable_hash, write_jsonl
from experiment.src.serialize import format_block, reference_tokenizer


def source_blocks(sources):
    return {
        label: [
            {"block_id": path, "file": path, "symbol": "", "start_line": 1, "text": source}
            for path, source in sorted(files.items())
        ]
        for label, files in sources.items()
    }


def generate_tasks(config=None):
    config = config or {}
    if config.get("stage", "smoke") != "smoke" or config.get("task_count", 3) != 3:
        raise ValueError("Only the three smoke candidates are implemented; pilot/main require independently designed templates")
    encoder, _ = reference_tokenizer(config)
    templates = read_json(Path(__file__).parents[1] / "templates" / "smoke.json")
    tasks = []
    for template in templates:
        sources = template.pop("sources")
        blocks = source_blocks(sources)
        index = 0
        while len(encoder.encode("".join(format_block(block) for block in blocks["buggy"]))) < config.get("target_tokens", 8000):
            path = f"utilities/series_{index:03d}.py"
            source = (
                f"def summarize_{index}(values):\n"
                "    items = tuple(values)\n"
                "    total = sum(items)\n"
                "    count = len(items)\n"
                "    average = total / count if count else 0\n"
                "    low = min(items) if items else 0\n"
                "    high = max(items) if items else 0\n"
                "    return total, count, average, low, high\n"
            )
            for label in sources:
                sources[label][path] = source
                blocks[label].append({"block_id": path, "file": path, "symbol": "", "start_line": 1, "text": source})
            index += 1
        for files in sources.values():
            for path, source in files.items():
                ast.parse(source, filename=path)
        task = {**template, "sources": sources, "blocks": blocks, "split": "smoke"}
        task["dataset_version"] = "candidates-v1"
        task["candidate_only_reasons"] = ["Repetitive synthetic distractors must be replaced and reviewed before research inference"]
        task["source_revision"] = stable_hash(sources)
        tasks.append(task)
    return tasks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--config")
    args = parser.parse_args()
    write_jsonl(args.output, generate_tasks(read_json(args.config) if args.config else None))


if __name__ == "__main__":
    main()
