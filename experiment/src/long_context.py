"""Compose and validate reproducible paired 32K/64K contexts."""
import argparse
from collections import Counter
from pathlib import Path
import random
import re

import tiktoken

from .common import read_json, read_jsonl, stable_hash, write_json, write_jsonl
from .generate import generate_tasks
from .serialize import format_block
from .validate import analyzer_verified

DOMAINS = ("invoice shipment asset contract membership schedule archive catalog ticket routing inventory "
           "pipeline project service order workspace report message").split()
OPEN_OR_DB = re.compile(r"\b(?:open|connect|execute|executemany|executescript)\s*\(")
PROMPT_HEADER = """Review only these defect types: unbound SQL input, incorrect call arguments, and unclosed file handles.
Assess the supplied Python files as source. External libraries supply their documented APIs.
Do not include payloads, reproduction steps, commands, or patches.
"""


def block(name, source, encoder):
    text = format_block({"file": name, "start_line": 1, "text": source})
    return {"file": name, "text": text, "tokens": len(encoder.encode_ordinary(text))}


def decoys(count, encoder):
    result = []
    for noun in DOMAINS[:count]:
        result.extend((
            block(f"storage/{noun}_index.py",
                  "from contextlib import closing\nimport sqlite3\n\n"
                  f"def load_{noun}(database_path, reference):\n"
                  "    with closing(sqlite3.connect(database_path)) as connection:\n"
                  f'        return connection.execute("SELECT id, state FROM {noun} WHERE reference = ?", (reference,)).fetchone()\n',
                  encoder),
            block(f"mapping/{noun}_state.py",
                  f"def choose_{noun}(states, requested, default):\n"
                  "    return states.get(requested, default)\n\n"
                  f"def summarize_{noun}(states, selected):\n"
                  f'    return choose_{noun}(states, selected, "pending").strip().lower()\n', encoder),
            block(f"io_tools/{noun}_reader.py",
                  f"def read_{noun}_header(path):\n"
                  '    with open(path, encoding="utf-8") as handle:\n'
                  "        return handle.readline().strip()\n", encoder),
        ))
    return result


def core_evidence(root, config):
    cores = read_jsonl(root / "core-tasks.jsonl")
    by_family = {task["family"]: task for task in cores}
    if set(by_family) != set(config["scope"]):
        raise ValueError("The requested families are not exactly covered by the core cases")
    analyzers = read_jsonl(root / "reference/analyzers.jsonl")
    witnesses = read_jsonl(root / "witnesses.jsonl")
    by_task = {row["task_id"]: row for row in witnesses}
    for task in cores:
        success, evidence = analyzer_verified(task, analyzers, root / "reference")
        if not success or by_task.get(task["task_id"], {}).get("witness_passed") is not True:
            raise ValueError(f"Core verification failed for {task['family']}: {evidence}")
        if any(set(files) != {task["a_block_id"], task["b_block_id"]} for files in task["sources"].values()):
            raise ValueError("A core must contain exactly the entry module and moving evidence")
    return by_family


def build_cores(scope):
    cores = []
    for task in generate_tasks({"stage": "pilot", "seed": 42, "target_tokens": 1200, "tasks_per_family": 1}):
        if task["family"] not in scope:
            continue
        selected = {task["a_block_id"], task["b_block_id"]}
        for label in task["sources"]:
            task["sources"][label] = {name: source for name, source in task["sources"][label].items() if name in selected}
            task["blocks"][label] = [item for item in task["blocks"][label] if item["file"] in selected]
        task["source_revision"] = stable_hash(task["sources"])
        cores.append(task)
    return cores


def eligible_blocks(project):
    return [{"file": row["file"], "text": format_block({"file": row["file"], "start_line": 1,
             "text": row["text"]}), "tokens": row["tokens"]}
            for row in project["blocks"] if not OPEN_OR_DB.search(row["text"])]


def pick_prefix(pool, allowance, start=()):
    chosen = list(start)
    used = {item["file"] for item in chosen}
    remaining = allowance - sum(item["tokens"] for item in chosen)
    for item in pool:
        if item["file"] not in used and item["tokens"] <= remaining:
            chosen.append(item)
            used.add(item["file"])
            remaining -= item["tokens"]
        if remaining < 240:
            break
    if remaining > max(600, int(0.025 * allowance)):
        raise ValueError("Insufficient independent background source for the length")
    return chosen


def mix_background(background, distractors):
    slots = {int((i + 1) * len(background) / (len(distractors) + 1)): [] for i in range(len(distractors))}
    for i, item in enumerate(distractors):
        slots[int((i + 1) * len(background) / (len(distractors) + 1))].append(item)
    return [item for index, source in enumerate(background) for item in (*slots.get(index, []), source)]


def assemble(ambient, entry, evidence, position, encoder, *, placement_tokens=None):
    evidence_size = evidence["tokens"] if placement_tokens is None else placement_tokens
    content_tokens = sum(item["tokens"] for item in ambient) + entry["tokens"] + evidence_size
    prefixes = [entry["tokens"]]
    for item in ambient:
        prefixes.append(prefixes[-1] + item["tokens"])
    cut = min(range(len(prefixes)), key=lambda i: abs(prefixes[i] - position * content_tokens))
    header = entry["text"] + "".join(item["text"] for item in ambient[:cut])
    context = header + evidence["text"] + "".join(item["text"] for item in ambient[cut:])
    observed = len(encoder.encode_ordinary(context))
    return context, observed, len(encoder.encode_ordinary(header)) / observed


def prepare(root, config, prompt, encoder, projects=None):
    cores = core_evidence(root, config)
    names = projects or [path.stem for path in sorted((root / "backgrounds").glob("*.json")) if path.stem != "selection"]
    maximum_decoys = decoys(max(config["decoys_per_family_by_round"]), encoder)
    bonus = sum(item["tokens"] for item in maximum_decoys)
    overhead = len(encoder.encode_ordinary(prompt)) + 24
    statuses = []
    prepared = root / "projects"
    prepared.mkdir(exist_ok=True)
    target_tokens = max(config["lengths"]) - overhead
    for name in names:
        project = read_json(root / "backgrounds" / f"{name}.json")
        pool = eligible_blocks(project)
        random.Random(f"{config['seed']}:{name}").shuffle(pool)
        try:
            # Save a superset from which all shorter backgrounds and tuning rounds are drawn.
            selected = pick_prefix(pool, target_tokens)
        except ValueError as error:
            statuses.append({"project": name, "excluded": str(error)})
            continue
        touches = {file for task in cores.values() for file in task["sources"]["buggy"]}
        filenames = {item["file"] for item in selected + maximum_decoys}
        if len(filenames) != len(selected) + len(maximum_decoys) or filenames & touches:
            raise ValueError("Context contains duplicate module paths")
        data = {"release": project["release"], "background": selected, "decoys": maximum_decoys,
                "core_source_hashes": {key: stable_hash(task["sources"]) for key, task in cores.items()}}
        data["content_hash"] = stable_hash(data)
        write_json(prepared / f"{name}.json", data)
        statuses.append({"project": name, "audited_candidate_hash": data["content_hash"],
                         "background_tokens": sum(item["tokens"] for item in selected), "decoy_tokens": bonus})
    selection = root / "project-selection.jsonl"
    if projects and selection.exists():
        updated = {row["project"]: row for row in read_jsonl(selection)}
        updated.update({row["project"]: row for row in statuses})
        statuses = list(updated.values())
    write_jsonl(selection, statuses)
    print(Counter("eligible" if "audited_candidate_hash" in row else "excluded" for row in statuses))


def contexts(project, cores, config, prompt, stage, encoder, *, excluded_examples=(), fixed_layout=False):
    name = project["release"]["project"]
    n = config["decoys_per_family_by_round"][stage]
    distractors = [item for item in project["decoys"][:n * 3] if item["file"] not in excluded_examples]
    overhead = len(encoder.encode_ordinary(prompt)) + 24
    fixed = sum(item["tokens"] for item in distractors)
    for family, task in sorted(cores.items()):
        entry = block(task["a_block_id"], task["sources"]["buggy"][task["a_block_id"]], encoder)
        evidence = {label: block(task["b_block_id"], files[task["b_block_id"]], encoder)
                    for label, files in task["sources"].items()}
        previous = []
        for length in config["lengths"]:
            max_size = max(item["tokens"] for item in evidence.values())
            allowance = length - overhead - fixed - entry["tokens"] - max_size
            background = previous = pick_prefix(project["background"], allowance, previous)
            ambient = mix_background(background, distractors)
            for position, fraction in config["positions"].items():
                for label, item in evidence.items():
                    text, actual, measured = assemble(ambient, entry, item, fraction, encoder,
                                                      placement_tokens=max_size if fixed_layout else None)
                    if (abs(actual + overhead - length) > config["length_tolerance"] * length
                            or abs(measured - fraction) > config["position_tolerance"]):
                        raise ValueError(f"Invalid position or length for {name}/{family}/{length}/{position}")
                    yield {"project": name, "family": family, "length": length, "position": position, "label": label,
                           "core_task_id": task["task_id"], "position_fraction": measured, "local_input_tokens": actual + overhead,
                           "context_hash": stable_hash(text), "context": text}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("experiment/configs/long-context-openai.json"))
    parser.add_argument("--make-cores", action="store_true", help="Write the three core pairs before analyzer verification")
    parser.add_argument("projects", nargs="*")
    args = parser.parse_args()
    config = read_json(args.config)
    if args.make_cores:
        args.root.mkdir(parents=True, exist_ok=True)
        target = args.root / "core-tasks.jsonl"
        cores = build_cores(config["scope"])
        if target.exists() and read_jsonl(target) != cores:
            raise ValueError("Core source already exists with another revision")
        write_jsonl(target, cores)
    else:
        prompt = PROMPT_HEADER + Path("experiment/prompts/review_v1.txt").read_text(encoding="utf-8")
        prepare(args.root, config, prompt, tiktoken.get_encoding("o200k_base"), args.projects)


if __name__ == "__main__":
    main()
