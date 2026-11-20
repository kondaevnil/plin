import argparse
from importlib.metadata import version
import random

from experiment.src.common import read_json, read_jsonl, stable_hash, write_jsonl


def reference_tokenizer(config=None):
    import tiktoken

    config = config or {}
    if config.get("tokenizer", "cl100k_base") != "cl100k_base" or config.get("tokenizer_version", "0.12.0") != "0.12.0":
        raise ValueError("Changing the reference tokenizer requires a new protocol implementation/version")
    if version("tiktoken") != "0.12.0":
        raise ValueError("Reference tokenizer requires tiktoken==0.12.0")
    encoder = tiktoken.get_encoding("cl100k_base")
    identity = {"package": "tiktoken", "version": "0.12.0", "encoding": "cl100k_base"}
    identity["vocabulary_hash"] = stable_hash([(key.hex(), rank) for key, rank in encoder._mergeable_ranks.items()])
    return encoder, identity


def format_block(block):
    end_line = block["start_line"] + len(block["text"].splitlines()) - 1
    return f'# File: {block["file"]} (original lines {block["start_line"]}-{end_line})\n```python\n{block["text"].rstrip()}\n```\n\n'


def render_order(task, label, condition, order, encoder, tokenizer):
    by_id = {block["block_id"]: block for block in task["blocks"][label]}
    context = "".join(format_block(by_id[block_id]) for block_id in order)
    positions = {}
    prefix = ""
    for block_id in order:
        block = by_id[block_id]
        rendered = format_block(block)
        if block_id in (task["a_block_id"], task["b_block_id"]):
            marker = "a" if block_id == task["a_block_id"] else "b"
            source_start = len(rendered.split("```python\n", 1)[0]) + len("```python\n")
            positions[f"{marker}_start"] = len(encoder.encode(prefix + rendered[:source_start]))
            positions[f"{marker}_end"] = len(encoder.encode(prefix + rendered[:source_start] + block["text"].rstrip()))
        prefix += rendered
    count = len(encoder.encode(context))
    positions["normalized_distance"] = abs(positions["a_start"] - positions["b_start"]) / count
    positions["boundary_gap"] = positions["a_start"] - positions["b_end"]
    return {
        **{key: task[key] for key in ("task_id", "template_id", "family", "category")},
        "variant_id": f'{task["task_id"]}:{condition}:{label}', "condition": condition, "label": label,
        "context": context, "context_hash": stable_hash(context), "source_hash": stable_hash(task["sources"][label]),
        "block_order": order, "positions": positions, "tokenizer": tokenizer, "code_context_tokens": count,
    }


def layout_valid(row, config=None):
    config = config or {}
    count = row["code_context_tokens"]
    pos = row["positions"]
    anchor = config.get("a_anchor", 0.875)
    tolerance = config.get("anchor_tolerance", 0.015)
    low, high = config.get("near_distance", [0.05, 0.125]) if row["condition"] == "near" else config.get("far_distance", [0.65, 0.8])
    return (
        abs(pos["a_start"] / count - anchor) <= tolerance
        and low <= pos["normalized_distance"] <= high
        and pos["b_end"] <= pos["a_start"]
        and pos["a_end"] <= count
    )


def serialize_tasks(tasks, config=None):
    config = config or {}
    encoder, tokenizer = reference_tokenizer(config)
    rows = []
    for task in tasks:
        shuffled = [block["block_id"] for block in task["blocks"]["buggy"] if block["block_id"] not in (task["a_block_id"], task["b_block_id"])]
        by_id = {block["block_id"]: block for block in task["blocks"]["buggy"]}
        lengths = {block_id: len(encoder.encode(format_block(block))) for block_id, block in by_id.items()}
        total = sum(lengths.values())
        rng = random.Random(f'{config.get("seed", 1729)}:{task["task_id"]}')
        for _ in range(32):
            rng.shuffle(shuffled)
            quartet = []
            for condition in ("near", "far"):
                band = config.get("near_distance", [0.05, 0.125]) if condition == "near" else config.get("far_distance", [0.65, 0.8])
                b_fraction = config.get("a_anchor", 0.875) - sum(band) / 2
                order = list(shuffled)
                for block_id, fraction in ((task["b_block_id"], b_fraction), (task["a_block_id"], config.get("a_anchor", 0.875))):
                    prefix = 0
                    insertion = len(order)
                    for index, other_id in enumerate(order):
                        if prefix + lengths[other_id] / 2 >= total * fraction:
                            insertion = index
                            break
                        prefix += lengths[other_id]
                    order.insert(insertion, block_id)
                for label in ("buggy", "clean"):
                    row = render_order(task, label, condition, order, encoder, tokenizer)
                    quartet.append(row)
            if all(layout_valid(row, config) for row in quartet):
                rows.extend(quartet)
                break
        else:
            raise ValueError(f'Cannot meet layout bands for {task["task_id"]}')
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--config")
    args = parser.parse_args()
    write_jsonl(args.output, serialize_tasks(read_jsonl(args.tasks), read_json(args.config) if args.config else None))


if __name__ == "__main__":
    main()
