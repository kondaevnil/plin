import argparse
import ast
from pathlib import Path
import random

from experiment.src.common import read_json, stable_hash, write_jsonl
from experiment.src.serialize import format_block, reference_tokenizer


TEMPLATE_DIR = Path(__file__).parents[1] / "templates" / "pilot"
DISTRACTOR_DIR = Path(__file__).parents[1] / "templates" / "distractors"


def substitute(text, mapping):
    for token in sorted(mapping, key=len, reverse=True):
        text = text.replace(token, mapping[token])
    return text


def substitute_value(value, mapping):
    if isinstance(value, str):
        return substitute(value, mapping)
    if isinstance(value, list):
        return [substitute_value(item, mapping) for item in value]
    if isinstance(value, dict):
        return {key: substitute_value(item, mapping) for key, item in value.items()}
    return value


def draw_names(template, rng):
    mapping = {}
    for token, options in template.get("renames", {}).items():
        if options:
            mapping[token] = rng.choice(options)
    combinations = template.get("witness_tokens", [])
    if combinations:
        mapping.update(rng.choice(combinations))
    for derived, (source, transform) in template.get("derived_tokens", {}).items():
        value = mapping[source]
        if transform == "strip_quotes":
            value = value.strip('"')
        else:
            raise ValueError(f"Unknown token transform {transform}")
        mapping[derived] = value
    return mapping


def sample_distractors(encoder, count_tokens, rng):
    """Accumulate distinct bank modules (shuffled order) until the token target is met."""
    modules = sorted(DISTRACTOR_DIR.glob("*.py"))
    rng.shuffle(modules)
    chosen = []
    total = 0
    for module in modules:
        text = module.read_text(encoding="utf-8")
        name = f"utilities/{module.stem}.py"
        rendered = format_block({"file": name, "start_line": 1, "text": text})
        tokens = len(encoder.encode(rendered))
        if tokens > 0.25 * count_tokens:
            continue
        chosen.append({"block_id": name, "file": name, "symbol": "", "start_line": 1, "text": text})
        total += tokens
        if total >= count_tokens:
            break
    if total < count_tokens * 0.75:
        raise ValueError("Distractor bank is too small for the configured target tokens")
    return chosen


def instantiate(template, family_prefix, index, encoder, config, rng):
    mapping = draw_names(template, rng)
    sources = {}
    for label, files in template["sources"].items():
        sources[label] = {name: substitute(text, mapping) for name, text in files.items()}
    extra = {name: substitute(text, mapping) for name, text in template.get("extra_files", {}).items()}
    for label in sources:
        sources[label].update(extra)
    for files in sources.values():
        for name, text in files.items():
            ast.parse(text, filename=name)
    filler = sample_distractors(encoder, int(config["target_tokens"] * 0.965), rng)
    blocks = {}
    for label in ("buggy", "clean"):
        entries = [dict(module) for module in filler]
        entries += [{"block_id": name, "file": name, "symbol": "", "start_line": 1, "text": text} for name, text in sources[label].items()]
        blocks[label] = entries
    sources = {label: {entry["file"]: entry["text"] for entry in blocks[label]} for label in blocks}
    a_file = substitute(template["a_file"], mapping)
    b_file = substitute(template["b_file"], mapping)
    annotation = substitute_value(template["annotation"], mapping)
    annotation["rule_id"] = template["rule_id"]
    annotation["reference_analyzer"] = template["reference_analyzer"]
    annotation["review_status"] = "pending"
    annotation["provenance"] = {"kind": "parameterized_rule_grounded", "source_revision": "pilot-v2"}
    witness = substitute_value(template["witness"], mapping)
    task = {
        "task_id": f"{family_prefix}_p{index:02d}",
        "template_id": template["template_id"],
        "source_group": template["template_id"],
        "family": template["family"],
        "category": template["category"],
        "split": "pilot",
        "sources": sources,
        "blocks": blocks,
        "a_block_id": a_file,
        "b_block_id": b_file,
        "annotation": annotation,
        "witness": witness,
        "dataset_version": "pilot-v2",
        "source_revision": stable_hash(sources),
    }
    return task


def generate_tasks(config=None):
    config = config or {}
    stage = config.get("stage", "smoke")
    encoder, _ = reference_tokenizer(config)
    if stage == "smoke":
        if config.get("task_count", 3) != 3:
            raise ValueError("Only the three smoke candidates are implemented; pilot/main require independently designed templates")
        templates = read_json(Path(__file__).parents[1] / "templates" / "smoke.json")
        tasks = []
        for template in templates:
            sources = template.pop("sources")
            blocks = {}
            for label, files in sources.items():
                blocks[label] = [
                    {"block_id": path, "file": path, "symbol": "", "start_line": 1, "text": source}
                    for path, source in files.items()
                ]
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
            task["dataset_version"] = "candidates-v2"
            task["candidate_only_reasons"] = ["Repetitive synthetic distractors must be replaced and reviewed before research inference"]
            task["source_revision"] = stable_hash(sources)
            tasks.append(task)
        return tasks
    if stage == "pilot":
        per_family = config.get("tasks_per_family")
        if type(per_family) is not int or per_family < 1:
            raise ValueError("Pilot stage requires a positive integer tasks_per_family")
        prefix_by_family = {}
        tasks = []
        for path in sorted(TEMPLATE_DIR.glob("*.json")):
            template = read_json(path)
            family_prefix = template["family"].split("_")[0][:4]
            if family_prefix in prefix_by_family:
                raise ValueError(f"Duplicate family prefix {family_prefix}")
            prefix_by_family[family_prefix] = True
            for index in range(1, per_family + 1):
                rng = random.Random(f"{config.get('seed', 42)}:{template['template_id']}:{index}")
                tasks.append(instantiate(template, family_prefix, index, encoder, config, rng))
        if config.get("task_count", len(tasks)) != len(tasks):
            raise ValueError("Pilot task_count must match the templates and tasks_per_family")
        return tasks
    raise ValueError("Only smoke and pilot stages are implemented; main requires additional independent lineages")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--config")
    args = parser.parse_args()
    write_jsonl(args.output, generate_tasks(read_json(args.config) if args.config else None))


if __name__ == "__main__":
    main()
