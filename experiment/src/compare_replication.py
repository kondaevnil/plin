"""Compare paired distance effects across the two pilot configurations."""
import argparse
from collections import defaultdict
from itertools import product
import random
from statistics import mean

from .analyze import PAIRED_METRICS, holm_adjust, observed
from .common import read_jsonl, stable_hash, write_json

MODEL_PAIRS = (("gpt-6-sol", "glm-4.6"), ("gpt-6-luna", "glm-4.5-air"))


def paired_effects(rows, model, label, field):
    effects = defaultdict(dict)
    for row in rows:
        if row["model_id"] == model and row["label"] == label and not row.get("quartet_excluded"):
            key = (row["family"], row["task_id"])
            condition = row["condition"]
            if condition in effects[key]:
                raise ValueError("Expected one response per model, task, label, and distance")
            effects[key][condition] = observed(row, field)
    return {key: int(value["far"]) - int(value["near"]) for key, value in effects.items()
            if value.get("near") is not None and value.get("far") is not None}


def cluster_contrast(current, baseline, iterations, rng):
    families = defaultdict(list)
    for key in sorted(current.keys() & baseline.keys()):
        families[key[0]].append(current[key] - baseline[key])
    names = sorted(families)
    if not names:
        return {"complete_tasks_by_family": {}, "effect": None, "bootstrap_95_ci": None, "permutation_p": None}
    means = [mean(families[name]) for name in names]
    effect = mean(means)
    permutations = [mean(sign * value for sign, value in zip(signs, means, strict=True))
                    for signs in product((-1, 1), repeat=len(means))]
    p = sum(abs(statistic) >= abs(effect) - 1e-12 for statistic in permutations) / len(permutations)
    draws = sorted(mean(mean(rng.choices(families[name], k=len(families[name])))
                        for name in rng.choices(names, k=len(names))) for _ in range(iterations))
    return {"complete_tasks_by_family": {name: len(families[name]) for name in names},
            "effect": effect, "bootstrap_95_ci": [draws[int((len(draws) - 1) * q)] for q in (0.025, 0.975)],
            "permutation_p": p}


def compare(current, baseline, iterations=10000, seed=20261123):
    if iterations < 1:
        raise ValueError("Bootstrap needs at least one draw")
    if any(row["mode"] != "live" or row["repetition"] != 0 for row in current + baseline):
        raise ValueError("Cross-run comparison needs live single-repeat scored rows")
    rng = random.Random(seed)
    groups = []
    for model, comparison in MODEL_PAIRS:
        for endpoint, label, field in PAIRED_METRICS:
            group = cluster_contrast(paired_effects(current, model, label, field),
                                     paired_effects(baseline, comparison, label, field), iterations, rng)
            groups.append(dict(group, model_id=model, baseline_model_id=comparison, endpoint=endpoint))
    for group, p in zip(groups, holm_adjust([row["permutation_p"] for row in groups]), strict=True):
        group["holm_adjusted_p"] = p
        group["significant_at_0_05"] = None if p is None else p <= 0.05
    current_hashes = {(r["family"], r["task_id"], r["variant_id"]): r["context_hash"] for r in current}
    baseline_hashes = {(r["family"], r["task_id"], r["variant_id"]): r["context_hash"] for r in baseline}
    nominal = current_hashes.keys() & baseline_hashes.keys()
    return {"scope": "exploratory comparison of two different run configurations",
            "method": "OpenAI minus GLM paired distance effect, equal family weights, family-level sign flips",
            "bootstrap_draws": iterations, "seed": seed, "nominal_variants_shared": len(nominal),
            "identical_context_hashes": sum(current_hashes[key] == baseline_hashes[key] for key in nominal),
            "current_scores_hash": stable_hash(current), "baseline_scores_hash": stable_hash(baseline),
            "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    write_json(args.output, compare(read_jsonl(args.current), read_jsonl(args.baseline)))


if __name__ == "__main__":
    main()
