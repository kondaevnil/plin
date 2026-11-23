import argparse
import ast
from pathlib import Path
import re

from experiment.src.common import read_json, read_jsonl, stable_hash, write_jsonl
from experiment.src.serialize import layout_valid, reference_tokenizer, render_order


def normalized_findings(artifact):
    if isinstance(artifact, list):
        return [{"rule": row["message-id"], "file": row["path"], "line": row["line"]} for row in artifact]
    findings = []
    for run in artifact["runs"]:
        for result in run.get("results", []):
            for location in result.get("locations", []):
                physical = location["physicalLocation"]
                findings.append({"rule": result["ruleId"], "file": physical["artifactLocation"]["uri"], "line": physical["region"]["startLine"]})
    return findings


def analyzer_verified(task, records, root):
    details = {}
    frozen_environments = set()
    annotation = task["annotation"]
    for label in ("buggy", "clean"):
        matches = [record for record in records if record.get("task_id") == task["task_id"] and record.get("label") == label]
        if len(matches) != 1:
            return False, {"reason": f"Expected exactly one {label} analyzer record"}
        record = matches[0]
        required = ("version", "configuration_hash", "command", "artifact", "artifact_hash", "environment_hash")
        if not all(record.get(key) for key in required) or not re.fullmatch(r"\d+\.\d+(?:\.\d+)?(?:[-+][\w.-]+)?", str(record.get("version", ""))):
            return False, {"reason": "Analyzer provenance is incomplete"}
        if record.get("analyzer") != annotation["reference_analyzer"] or record.get("exit_code") not in (0, 2):
            return False, {"reason": "Unexpected analyzer or failed invocation"}
        if record.get("source_hash") != stable_hash(task["sources"][label]):
            return False, {"reason": "Analyzer source hash is stale"}
        frozen_environments.add((record["version"], record["configuration_hash"], record["environment_hash"]))
        artifact = read_json(root / record["artifact"])
        if stable_hash(artifact) != record["artifact_hash"]:
            return False, {"reason": "Analyzer artifact hash mismatch"}
        findings = normalized_findings(artifact)
        sites = (annotation["defect_site"], annotation["evidence_site"])
        target = [finding for finding in findings if finding["rule"] == annotation["rule_id"] and any(finding["file"] == site["file"] and site["lines"][0] <= finding["line"] <= site["lines"][-1] for site in sites)]
        if bool(target) != (label == "buggy"):
            return False, {"reason": f"Target finding does not switch for {label}", "findings": findings}
        details[label] = {"version": record["version"], "findings": findings, "artifact_hash": record["artifact_hash"]}
    if len(frozen_environments) != 1:
        return False, {"reason": "Analyzer version, configuration, or environment differs between labels"}
    return True, details


def witness_verified(task, witnesses):
    matches = [row for row in witnesses if row.get("task_id") == task["task_id"]]
    if len(matches) != 1:
        return False
    return matches[0].get("witness_passed") is True


def approved_review(task_id, source_hashes, reviews):
    matches = [row for row in reviews if row.get("task_id") == task_id]
    if len(matches) != 1:
        return None
    review = matches[0]
    if not all(isinstance(review.get(key), str) and review[key].strip()
               for key in ("reviewer", "author", "justification")):
        return None
    if (review.get("decision") == "approved"
            and review["reviewer"].strip().casefold() != review["author"].strip().casefold()
            and review.get("source_hashes") == source_hashes
            and review.get("evidence_necessary") is True
            and review.get("clean_scoped_review") is True):
        return review
    return None


def approved_automated_review(task_id, source_hashes, reviews, model):
    matches = [row for row in reviews if row.get("task_id") == task_id]
    if len(matches) != 1:
        return None
    review = matches[0]
    confirmations = ("intended_bug_present", "evidence_necessary", "clean_scoped", "no_unintended_bug")
    if (review.get("decision") == "approved" and review.get("reviewer_type") == "automated"
            and review.get("reviewer_model") == model and review.get("source_hashes") == source_hashes
            and isinstance(review.get("provider_request_id"), str) and review["provider_request_id"].strip()
            and isinstance(review.get("rationale"), str) and review["rationale"].strip()
            and all(review.get(key) is True for key in confirmations)):
        return review
    return None


def validate_task(task, variants, encoder, tokenizer, witnesses, analyzers, artifact_root, config, reviews):
    checks = {}
    reasons = []
    try:
        for sources in task["sources"].values():
            for path, source in sources.items():
                compile(ast.parse(source, filename=path), path, "exec")
        checks["parse_compile"] = True
    except (SyntaxError, ValueError, TypeError) as error:
        checks["parse_compile"] = False
        reasons.append(str(error))
    blocks_valid = True
    for label, blocks in task["blocks"].items():
        sources = task["sources"][label]
        blocks_valid &= len({block["block_id"] for block in blocks}) == len(blocks)
        blocks_valid &= len(blocks) == len(sources)
        for block in blocks:
            blocks_valid &= block["start_line"] == 1 and block["file"] in sources and block["text"] == sources.get(block["file"])
    checks["complete_file_blocks"] = bool(blocks_valid)
    buggy = {block["block_id"]: block for block in task["blocks"]["buggy"]}
    clean = {block["block_id"]: block for block in task["blocks"]["clean"]}
    checks["predefined_b_only_repair"] = (
        buggy.keys() == clean.keys()
        and all(buggy[key] == clean[key] for key in buggy if key != task["b_block_id"])
        and buggy.get(task["b_block_id"]) != clean.get(task["b_block_id"])
    )
    expected_ids = {f'{task["task_id"]}:{condition}:{label}' for condition in ("near", "far") for label in ("buggy", "clean")}
    checks["quartet"] = len(variants) == 4 and {row["variant_id"] for row in variants} == expected_ids
    checks["source_and_context_integrity"] = True
    checks["layout"] = True
    checks["no_answer_markers"] = True
    checks["near_far_length"] = True
    for row in variants:
        try:
            rebuilt = render_order(task, row["label"], row["condition"], row["block_order"], encoder, tokenizer)
            checks["source_and_context_integrity"] &= row == rebuilt and len(row["block_order"]) == len(set(row["block_order"])) and set(row["block_order"]) == {block["block_id"] for block in task["blocks"][row["label"]]}
            checks["layout"] &= layout_valid(rebuilt, config)
            checks["no_answer_markers"] &= re.search(r"(?im)^\s*#.*(?:expected[- ]?(?:warning|error)|noinspection|noqa|buggy|clean|CWE-\d+|py/sql-injection|py/file-not-closed)", row["context"]) is None
        except (KeyError, ValueError, TypeError):
            checks["source_and_context_integrity"] = False
    for label in ("buggy", "clean"):
        pair = [row for row in variants if row["label"] == label]
        if len(pair) != 2:
            checks["near_far_length"] = False
            continue
        lengths = [row["code_context_tokens"] for row in pair]
        checks["near_far_length"] &= (max(lengths) - min(lengths)) / max(lengths) <= config.get("length_tolerance", 0.005)
    checks["witness_tests"] = witness_verified(task, witnesses)
    checks["reference_analyzer"], analyzer_details = analyzer_verified(task, analyzers, artifact_root)
    checks["research_candidate_ready"] = not task.get("candidate_only_reasons")
    source_hashes = {label: stable_hash(sources) for label, sources in task["sources"].items()}
    automated_model = config.get("automated_source_review_model")
    if automated_model:
        review = approved_automated_review(task["task_id"], source_hashes, reviews or [], automated_model)
        checks["automated_source_review"] = review is not None
    else:
        review = approved_review(task["task_id"], source_hashes, reviews or [])
    needs_review = config.get("require_independent_source_review") or (reviews is not None and not automated_model)
    if needs_review:
        checks["independent_review"] = review is not None
    review_status = "approved" if review else "pending"
    if not needs_review and not automated_model and checks["witness_tests"]:
        review_status = "witness_passed"
    reasons.extend(task.get("candidate_only_reasons", []))
    reasons.extend(key for key, passed in checks.items() if not passed and key not in reasons)
    return {
        "task_id": task["task_id"], "accepted": all(checks.values()), "checks": checks, "reasons": reasons,
        "rendered_hashes": {row["variant_id"]: row["context_hash"] for row in variants},
        "source_hashes": source_hashes,
        "analyzer_details": analyzer_details,
        "review_status": review_status,
        "reviewer_type": ("automated" if automated_model else "human") if review else None,
        "reviewer_model": automated_model if review else None,
        "review_record_hash": stable_hash(review) if review else None,
    }


def validate_tasks(tasks, rendered, witnesses=None, analyzers=None, artifact_root=None, config=None, *, reviews=None):
    config = config or {}
    if config.get("automated_source_review_model") and config.get("require_independent_source_review"):
        raise ValueError("Select one source-review policy")
    if len({task["task_id"] for task in tasks}) != len(tasks):
        raise ValueError("Duplicate task IDs")
    task_ids = {task["task_id"] for task in tasks}
    if any(row["task_id"] not in task_ids for row in rendered):
        raise ValueError("Rendered row refers to unknown task")
    if reviews is not None and any(row.get("task_id") not in task_ids for row in reviews):
        raise ValueError("Source review refers to an unknown task")
    encoder, tokenizer = reference_tokenizer(config)
    return [validate_task(task, [row for row in rendered if row["task_id"] == task["task_id"]],
                          encoder, tokenizer, witnesses or [], analyzers or [], Path(artifact_root or "."),
                          config, reviews) for task in tasks]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--rendered", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--witnesses")
    parser.add_argument("--analyzers")
    parser.add_argument("--config")
    parser.add_argument("--reviews", help="Independent source review records bound to both source hashes")
    args = parser.parse_args()
    records = validate_tasks(
        read_jsonl(args.tasks), read_jsonl(args.rendered),
        read_jsonl(args.witnesses) if args.witnesses else None,
        read_jsonl(args.analyzers) if args.analyzers else None,
        Path(args.analyzers).parent if args.analyzers else None,
        read_json(args.config) if args.config else None,
        reviews=read_jsonl(args.reviews) if args.reviews else None,
    )
    write_jsonl(args.output, records)


if __name__ == "__main__":
    main()
