"""Score long-context cells and matched repository contrasts from saved responses."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations, product
import math
from pathlib import Path

from .analyze import condition_metrics, holm_adjust
from .common import read_json, read_jsonl, stable_hash, write_json, write_jsonl
from .long_context import core_evidence
from .long_context_run import parse_benchmark_response
from .mechanical_review import adjudicate, cites_other_fragment

ENDPOINTS = (("ordinary_recall", "buggy", "target_detected"),
             ("target_fpr", "clean", "target_false_positive"))


def binomial_limits(k, n, alpha=0.05):
    """Clopper–Pearson interval obtained by inverting the two binomial tails."""
    if not n:
        return None

    def cdf(at, p):
        return sum(math.comb(n, j) * p**j * (1-p)**(n-j) for j in range(at + 1))

    def inverse(at, threshold):
        low, high = 0.0, 1.0
        for _ in range(44):
            middle = (low + high) / 2
            if cdf(at, middle) > threshold:
                low = middle
            else:
                high = middle
        return (low + high) / 2

    low = 0.0 if k == 0 else inverse(k - 1, 1 - alpha / 2)
    high = 1.0 if k == n else inverse(k, alpha / 2)
    return [low, high]


def paired_change(left, right):
    paired = sorted(key for key in left.keys() & right.keys() if left[key] is not None and right[key] is not None)
    n = len(paired)
    if not n:
        return {"complete_pairs": 0, "effect": None, "ci95": None, "p": None}
    up = sum(int(right[key]) - int(left[key]) == 1 for key in paired)
    down = sum(int(right[key]) - int(left[key]) == -1 for key in paired)
    total = up + down
    p = min(1.0, 2 * sum(math.comb(total, k) for k in range(min(up, down) + 1)) / 2**total)
    # Two 97.5% exact binomial intervals give 95% simultaneous coverage by the union bound.
    lo_plus, hi_plus = binomial_limits(up, n, alpha=0.025)
    lo_minus, hi_minus = binomial_limits(down, n, alpha=0.025)
    return {"complete_pairs": n, "positive_only": up, "negative_only": down, "effect": (up-down)/n,
            "ci95": [max(-1.0, lo_plus-hi_minus), min(1.0, hi_plus-lo_minus)], "p": p}


def cell_key(row):
    return (row["model_id"], row["family"], row["length"], row["position"])


def target_review(row, outcome, response, review, annotation):
    request_id = row["request_id"]
    if review is None:
        raise ValueError(f"Missing adjudication for usable response {request_id}")
    if review["response_hash"] != stable_hash(outcome["raw_response"]):
        raise ValueError(f"Adjudication response hash mismatch for {request_id}")
    if (review["reviewer_type"] not in {"assistant", "human"}
            or not review["reviewer"].strip() or not review["notes"].strip()):
        raise ValueError(f"Invalid adjudication provenance for {request_id}")

    detected = review["target_detected"]
    strict = review.get("strict_detected")
    false_positive = review["target_false_positive"]
    if row["label"] == "buggy":
        valid = (type(detected) is bool and (strict is None or type(strict) is bool)
                 and false_positive is None and (detected or not strict))
    elif row["label"] == "clean":
        valid = detected is None and strict is None and type(false_positive) is bool
    else:
        valid = False
    if not valid:
        raise ValueError(f"Invalid target verdict for {request_id} ({row['label']})")

    index = review["finding_index"]
    if index is not None and (type(index) is not int or not 0 <= index < len(response["bugs"])):
        raise ValueError(f"Invalid finding index for {request_id}")
    positive = detected is True or false_positive is True
    if positive and index is None:
        raise ValueError(f"Positive verdict requires a specific finding for {request_id}")

    return {"reviewer": review["reviewer"], "reviewer_type": review["reviewer_type"],
            "target_detected": detected, "strict_detected": strict, "target_false_positive": false_positive,
            "evidence_cited": positive and cites_other_fragment(response["bugs"][index], annotation),
            "valid_unrelated_findings": None, "false_findings": None,
            "finding_index": index, "notes": review["notes"]}


def score_main_responses(planned, completed, cores, tolerance, adjudications, usage_drift=None):
    reviews = {} if adjudications is None else {review["request_id"]: review for review in adjudications}
    if adjudications is not None and len(reviews) != len(adjudications):
        raise ValueError("Each request must have exactly one adjudication")
    scored = []
    for row in planned:
        record = dict(row)
        request_id = row["request_id"]
        outcome = completed.get(request_id, {})
        response = parse_benchmark_response(outcome, row["length"], tolerance,
                                            verify_usage=usage_drift is None, usage_drift=usage_drift)
        record["runtime_parse_status"] = outcome.get("parse_status", "unavailable")
        record["parse_status"] = "ok" if response is not None else "unavailable"
        record["outcome_usable"] = response is not None
        if response is not None:
            task = cores[row["family"]]
            if adjudications is None:
                verdict = adjudicate(response["bugs"], row["label"], task["category"], task["annotation"], 3)
            else:
                verdict = target_review(row, outcome, response, reviews.pop(request_id, None), task["annotation"])
            record.update(verdict, provider_input_tokens=outcome["usage"]["prompt_tokens"])
        scored.append(record)
    if reviews:
        raise ValueError(f"Adjudications for {len(reviews)} unknown or unusable responses")
    return scored


def score_and_analyze(root, output, config, *, adjudications, usage_drift=None):
    cores = core_evidence(root, config)
    history = read_jsonl(root / "attempts.jsonl")
    expected = read_jsonl(root / "expected.jsonl")
    planned = [row for row in expected if row["phase"] == "main"]
    if not planned:
        raise ValueError("The main experiment has no admitted blocks")
    completed = {row["request_id"]: row for row in history if row["phase"] == "main" and row["terminal"]}
    scored = score_main_responses(planned, completed, cores, config["length_tolerance"], adjudications,
                                  usage_drift=usage_drift)

    groups = defaultdict(list)
    for row in scored:
        groups[cell_key(row)].append(row)
    models = sorted({row["model_id"] for row in planned})
    families = config["scope"]
    lengths = config["lengths"]
    positions = sorted(config["positions"], key=config["positions"].__getitem__)
    expected_cells = set(product(models, families, lengths, positions))
    if groups.keys() != expected_cells:
        raise ValueError("At least one model/family/length/position cell was never admitted")

    metrics = []
    incomplete_cells = []
    for key in sorted(expected_cells):
        if key not in groups:
            incomplete_cells.append(list(key))
            continue
        rows = groups[key]
        model, family, length, position = key
        entry = condition_metrics(rows)
        if not entry["ordinary_n"] or not entry["clean_n"]:
            incomplete_cells.append(list(key))
            continue
        counts = entry["target_confusion"]
        metrics.append({"model": model, "family": family, "length": length, "position": position,
                        **entry, "recall_95_ci": binomial_limits(counts["tp"], entry["ordinary_n"]),
                        "fpr_95_ci": binomial_limits(counts["fp"], entry["clean_n"])})

    contrasts = []

    def add(kind, left, right):
        for endpoint, label, field in ENDPOINTS:
            a, b = ({row["project"]: row.get(field) if row["outcome_usable"] else None
                     for row in groups[key] if row["label"] == label} for key in (left, right))
            contrasts.append({"contrast": kind, "left": list(left), "right": list(right), "endpoint": endpoint,
                              "planned_pairs": len(a.keys() & b.keys()), **paired_change(a, b)})

    for family, length, position in product(families, lengths, positions):
        for left, right in combinations(models, 2):
            add("model", (left, family, length, position), (right, family, length, position))
    for model, family, position in product(models, families, positions):
        for left, right in combinations(lengths, 2):
            add("length", (model, family, left, position), (model, family, right, position))
    for model, family, length in product(models, families, lengths):
        for left, right in combinations(positions, 2):
            add("position", (model, family, length, left), (model, family, length, right))
    for model, length, position in product(models, lengths, positions):
        for left, right in combinations(families, 2):
            add("family", (model, left, length, position), (model, right, length, position))
    for row, p in zip(contrasts, holm_adjust([row["p"] for row in contrasts]), strict=True):
        row["holm_p"] = p
        row["significant"] = None if p is None else p <= 0.05

    charges = defaultdict(float)
    uncertain = Counter()
    charges["access"] = sum(row["usage_cost_usd"] for row in read_json(root / "access.json"))
    if (root / "flex-check.json").exists():
        charges["access"] += sum(row["cost_usd"] if row["cost_usd"] is not None else 0.05
                                 for row in read_json(root / "flex-check.json"))
    for row in history:
        cost = row["cost_usd"]
        charges[row["phase"]] += row["reserved_usd"] if cost is None else cost
        if cost is None:
            uncertain[row["phase"]] += 1
    usage_ok = [row for row in completed.values() if row.get("usage", {}).get("prompt_tokens") is not None]
    token_counts = {str(length): [min(row["usage"]["prompt_tokens"] for row in usage_ok if row["length"] == length),
                                  max(row["usage"]["prompt_tokens"] for row in usage_ok if row["length"] == length)]
                    for length in lengths if any(row["length"] == length for row in usage_ok)}
    result = {
        "cells": metrics, "incomplete_cells": incomplete_cells, "contrasts": contrasts, "scored_hash": stable_hash(scored),
        "spend_usd": dict(charges), "unpriced_attempts": dict(uncertain),
        "total_charged_upper_usd": sum(charges.values()), "tuning": read_json(root / "tuning.json"),
        "projects": read_json(root / "main-projects.json"),
        "planned_logical_requests": len(planned), "terminal_logical_requests": len(completed),
        "usable_requests": sum(row["outcome_usable"] for row in scored),
        "rescored_recovered": sum(row["outcome_usable"] and row["runtime_parse_status"] != "ok" for row in scored),
        "terminal_status": dict(Counter(row.get("finish_reason") or row.get("error") or "unavailable"
                                        for row in completed.values())),
        "provider_input_token_ranges": token_counts,
        "completion_reasoning_tokens": sum(row["usage"].get("completion_tokens_details", {}).get("reasoning_tokens", 0)
                                           for row in usage_ok),
        "max_output_tokens_observed": max(row["usage"]["completion_tokens"] for row in usage_ok),
    }
    result["outcome_scoring"] = {"method": "mechanical_v1"}
    if adjudications is not None:
        result["outcome_scoring"] = {
            "method": "semantic_target_v1",
            "adjudications_hash": stable_hash(adjudications),
            "core_sources_hash": stable_hash({family: task["sources"] for family, task in cores.items()}),
            "reviewer_type_counts": dict(Counter(review["reviewer_type"] for review in adjudications)),
            "human_review_complete": all(review["reviewer_type"] == "human" for review in adjudications),
        }
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "scored.jsonl", scored)
    write_json(output / "analysis.json", result)
    print("Cells", len(metrics), "tests", len(contrasts), "significant", sum(c["significant"] is True for c in contrasts),
          "usable", result["usable_requests"], "spend", round(result["total_charged_upper_usd"], 4))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    scoring = parser.add_mutually_exclusive_group(required=True)
    scoring.add_argument("--adjudications", type=Path, help="Explicit semantic verdicts for all usable main responses")
    scoring.add_argument("--mechanical-baseline", action="store_true", help="Reproduce the historical location/category proxy")
    parser.add_argument("--usage-drift", type=float, help="Prompt-token window for providers whose tokenizer drifts from the local estimate; also relaxes the reasoning-token requirement (third-party lanes)")
    args = parser.parse_args()
    score_and_analyze(args.root, args.output, read_json(args.root / "locked-config.json")["config"],
                      adjudications=read_jsonl(args.adjudications) if args.adjudications else None,
                      usage_drift=args.usage_drift)


if __name__ == "__main__":
    main()
