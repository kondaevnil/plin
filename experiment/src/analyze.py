import argparse
import math
import random
from collections import Counter, defaultdict
from operator import itemgetter
from statistics import mean

from experiment.src.common import read_jsonl, stable_hash, write_json


PAIRED_METRICS = (
    ("strict", "buggy", "strict_detected"),
    ("ordinary", "buggy", "target_detected"),
    ("fpr", "clean", "target_false_positive"),
)


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def observed(row, field):
    return row.get(field) if row.get("outcome_usable") else None


def condition_metrics(rows):
    buggy = [observed(row, "target_detected") for row in rows if row["label"] == "buggy"]
    strict = [observed(row, "strict_detected") for row in rows if row["label"] == "buggy"]
    clean = [observed(row, "target_false_positive") for row in rows if row["label"] == "clean"]
    b = [value for value in buggy if value is not None]
    s = [value for value in strict if value is not None]
    c = [value for value in clean if value is not None]
    tp, fp, fn, tn = sum(b), sum(c), len(b) - sum(b), len(c) - sum(c)
    precision, recall = ratio(tp, tp + fp), ratio(tp, len(b))
    issue_rows = [row for row in rows if row.get("outcome_usable") and row.get("false_findings") is not None and row.get("valid_unrelated_findings") is not None and (row.get("target_detected") is not None if row["label"] == "buggy" else row.get("target_false_positive") is not None)]
    issue_tp = sum(row["valid_unrelated_findings"] + (row["target_detected"] if row["label"] == "buggy" else 0) for row in issue_rows)
    issue_fp = sum(row["false_findings"] for row in issue_rows)
    strict_success = [bool(row["strict_detected"] if row["label"] == "buggy" else not row["target_false_positive"]) and row["false_findings"] == 0 for row in issue_rows if row["label"] == "clean" or row.get("strict_detected") is not None]
    return {
        "requests": len(rows), "buggy_expected": len(buggy), "clean_expected": len(clean),
        "ordinary_recall": ratio(tp, len(b)), "ordinary_n": len(b),
        "strict_recall": ratio(sum(s), len(s)), "strict_n": len(s),
        "target_fpr": ratio(fp, len(c)), "clean_n": len(c),
        "target_confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "target_presence_accuracy": ratio(tp + tn, len(b) + len(c)),
        "target_presence_balanced_accuracy": (recall + ratio(tn, len(c))) / 2 if b and c else None,
        "target_presence_precision": precision, "target_presence_recall": recall,
        "target_presence_f1": ratio(2 * tp, 2 * tp + fp + fn),
        "issue_precision": ratio(issue_tp, issue_tp + issue_fp), "issue_rows": len(issue_rows),
        "issue_recall": None, "issue_f1": None,
        "strict_review_success": ratio(sum(strict_success), len(strict_success)), "strict_review_n": len(strict_success),
        "evidence_citation_rate": ratio(sum(observed(row, "evidence_cited") is True for row in rows), sum(observed(row, "evidence_cited") is not None for row in rows)),
    }


def paired(rows, label, field):
    tasks = defaultdict(dict)
    for row in rows:
        tasks[row["task_id"]]
        if row["label"] == label:
            if row["condition"] in tasks[row["task_id"]]:
                raise ValueError("Duplicate task/condition in an analysis group")
            tasks[row["task_id"]][row["condition"]] = observed(row, field)
    table = Counter()
    lower = upper = 0
    for values in tasks.values():
        near, far = values.get("near"), values.get("far")
        if near is not None and far is not None:
            table[(near, far)] += 1
        lower += (int(far) if far is not None else 0) - (int(near) if near is not None else 1)
        upper += (int(far) if far is not None else 1) - (int(near) if near is not None else 0)
    n = sum(table.values())
    near_only, far_only = table[(True, False)], table[(False, True)]
    discordant = near_only + far_only
    p = min(1.0, 2 * sum(math.comb(discordant, k) for k in range(min(near_only, far_only) + 1)) / 2 ** discordant) if discordant else 1.0
    return {"complete_pairs": n, "expected_pairs": len(tasks), "excluded_pairs": len(tasks) - n,
            "both_correct": table[(True, True)], "near_only": near_only, "far_only": far_only, "neither": table[(False, False)],
            "delta_far_minus_near": ratio(far_only - near_only, n), "mcnemar_exact_p_exploratory": p if n else None,
            "missing_outcome_delta_bounds": [ratio(lower, len(tasks)), ratio(upper, len(tasks))]}


def bootstrap_deltas(rows, iterations, seed, group_key):
    families = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for row in rows:
        families[row["family"]][row["template_id"]][row["task_id"]].append(row)
    rng = random.Random(seed)
    effects = defaultdict(list)
    for _ in range(iterations):
        sample = []
        for templates in families.values():
            names = sorted(templates)
            for draw, template in enumerate(rng.choices(names, k=len(names))):
                tasks = templates[template]
                task_names = sorted(tasks)
                for task_draw, task in enumerate(rng.choices(task_names, k=len(task_names))):
                    sample.extend(dict(row, task_id=f"{row['family']}:{draw}:{task_draw}") for row in tasks[task])
        groups = defaultdict(list)
        for row in sample:
            groups[group_key(row)].append(row)
        for key, group in groups.items():
            for metric, label, field in PAIRED_METRICS:
                value = paired(group, label, field)["delta_far_minus_near"]
                if value is not None:
                    effects[(*key, metric)].append(value)
    intervals = {}
    for key, values in effects.items():
        values.sort()
        intervals[key] = [values[int((len(values) - 1) * 0.025)], values[int((len(values) - 1) * 0.975)]]
    return intervals


def holm_adjust(probabilities):
    adjusted = [None] * len(probabilities)
    tested = [(p, index) for index, p in enumerate(probabilities) if p is not None]
    previous = 0.0
    for rank, (p, index) in enumerate(sorted(tested)):
        previous = max(previous, min(1.0, p * (len(probabilities) - rank)))
        adjusted[index] = previous
    return adjusted


def adjust_paired_tests(groups):
    by_mode = defaultdict(list)
    for group in groups:
        by_mode[group["mode"]].extend(group["comparisons"].values())
    for comparisons in by_mode.values():
        adjusted = holm_adjust([item["mcnemar_exact_p_exploratory"] for item in comparisons])
        for item, probability in zip(comparisons, adjusted, strict=True):
            item["holm_adjusted_p"] = probability
            item["significant_at_0_05"] = None if probability is None else probability <= 0.05


def analyze(rows, bootstrap=10000, seed=20261111, *, by_family=False):
    if bootstrap < 0:
        raise ValueError("Bootstrap count must be nonnegative")
    ids = [row["request_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Scored requests must be unique")
    if len({row.get("dataset_hash") for row in rows}) > 1:
        raise ValueError("Analyze one dataset version at a time")
    for row in rows:
        if row["condition"] not in {"near", "far"} or row["label"] not in {"buggy", "clean"} or row["mode"] not in {"mock", "live"}:
            raise ValueError("Unknown condition, label, or mode")
    fields = ("mode", "model_id", "repetition")
    group_key = itemgetter(*fields, "family") if by_family else itemgetter(*fields)
    intervals = bootstrap_deltas([row for row in rows if not row.get("quartet_excluded")], bootstrap, seed, group_key)
    groups = defaultdict(list)
    for row in rows:
        groups[group_key(row)].append(row)
    results = []
    for key, group in sorted(groups.items()):
        mode, model, repetition, *family = key
        accepted = [row for row in group if not row.get("quartet_excluded")]
        comparisons = {}
        for metric, label, field in PAIRED_METRICS:
            comparisons[metric] = paired(accepted, label, field)
            comparisons[metric]["hierarchical_bootstrap_95_ci"] = intervals.get((*key, metric))
        latencies = [row["attempt_latency_seconds"] for row in group if row.get("attempt_count", 0)]
        double = [row for row in group if row.get("review_count", 0) >= 2]
        results.append({"mode": mode, "model_id": model, "repetition": repetition,
                        "conditions": {condition: condition_metrics([row for row in accepted if row["condition"] == condition]) for condition in ("near", "far")},
                        "comparisons": comparisons, "tasks": len({row["task_id"] for row in accepted}),
                        "templates": len({row["template_id"] for row in accepted}),
                        "excluded_tasks": len({row["task_id"] for row in group if row.get("quartet_excluded")}),
                        "exclusion_reasons": sorted({reason for row in group for reason in row.get("exclusion_reasons", [])}),
                        "families": dict(Counter(row["family"] for row in group)),
                        "transport_failures": sum(row["transport_status"] == "error" for row in group),
                        "missing_requests": sum(row["transport_status"] == "missing" for row in group),
                        "invalid_outputs": sum(row["parse_status"] == "invalid" for row in group),
                        "invalid_output_rate": ratio(sum(row["parse_status"] == "invalid" for row in group), sum(row["transport_status"] == "ok" for row in group)),
                        "pending_reviews": sum(row["review_status"] != "reviewed" for row in group),
                        "double_reviewed": len(double), "review_agreement": ratio(sum(not row["review_disagreement"] for row in double), len(double)),
                        "estimated_cost": sum(row["attempt_cost"] for row in group) if all(row["attempt_cost"] is not None for row in group) else None,
                        "known_estimated_cost": sum(row["known_attempt_cost"] for row in group),
                        "unknown_cost_attempts": sum(row["unknown_cost_attempts"] for row in group),
                        "mean_request_transport_seconds": mean(latencies) if latencies else None})
        if family:
            results[-1]["family"] = family[0]
    adjust_paired_tests(results)
    return {"schema_version": 1, "scored_hash": stable_hash(rows), "dataset_hash": rows[0].get("dataset_hash") if rows else None, "bootstrap_iterations": bootstrap, "seed": seed,
            "status": "exploratory_pipeline_output", "groups": results, "by_family": by_family,
            "multiplicity": "Holm over all planned near/far endpoint comparisons within each run mode",
            "limitations": ["Mock output is a plumbing test and provides no evidence about model performance.",
                            "Exact McNemar is exploratory; template clustering violates its independent-pair assumption.",
                            "Percentile intervals resample templates within family, then tasks, preserving all models and conditions together; few templates can produce degenerate intervals.",
                            "Main mixed-effects inference, cross-model contrasts and pilot-informed power simulation remain unimplemented.",
                            "Issue recall/F1 require a complete issue-level oracle and remain unavailable; target-presence F1 is a sample classification metric.",
                            "Entirely unattempted requests require the expected-request manifest at scoring; observed rows alone cannot reveal absent tasks/models.",
                            "Report composition/validation/provenance and examples require review of dataset and inference artifacts alongside this outcome report."]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scored", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--bootstrap", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=20261111)
    parser.add_argument("--by-family", action="store_true", help="Compute separate metrics and contrasts per model and bug family")
    args = parser.parse_args()
    write_json(args.output, analyze(read_jsonl(args.scored), args.bootstrap, args.seed, by_family=args.by_family))


if __name__ == "__main__":
    main()
