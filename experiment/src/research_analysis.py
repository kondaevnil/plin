import argparse
from collections import defaultdict
from statistics import mean, variance

from .analyze import condition_metrics
from .common import read_jsonl, write_json
from .power import interval


ENDPOINTS = {"detection": ("buggy", "strict_detected"), "false_positive": ("clean", "target_false_positive")}


def summarize(rows, forecast_reserve=None, variance_only=False):
    if not rows or len({(row["mode"], row["dataset_hash"], row["run_hash"]) for row in rows}) != 1:
        raise ValueError("Provide scored requests from exactly one mode, dataset and run")
    models = sorted({row["model_id"] for row in rows})
    retained = [row for row in rows if not row.get("quartet_excluded")]
    estimate = {}
    for endpoint, (label, field) in ENDPOINTS.items():
        grouped = defaultdict(list)
        for row in retained:
            if row["label"] != label:
                continue
            key = (row["task_id"], row["model_id"], row["condition"])
            usable = row["outcome_usable"] and row["review_status"] == "reviewed" and row["independent_review_count"] >= 2
            grouped[key].append(row[field] if usable else None)
        cells = {}
        for key, values in grouped.items():
            observed = [int(value) for value in values if value is not None]
            cells[key] = {
                "rate": mean(observed) if observed else None, "observed": len(observed), "expected": len(values),
                "positives": sum(observed),
                "within": variance(observed) if len(observed) >= 2 else None,
            }
        paired = []
        replicated_contrasts = []
        bounds = []
        model_deltas = defaultdict(list)
        for task in sorted({key[0] for key in cells}):
            differences, noise, lower, upper = [], [], [], []
            for model in models:
                near = cells.get((task, model, "near"))
                far = cells.get((task, model, "far"))
                if near is None or far is None:
                    lower.append(-1)
                    upper.append(1)
                    continue
                lower.append(far["positives"] / far["expected"]
                             - (near["positives"] + near["expected"] - near["observed"]) / near["expected"])
                upper.append((far["positives"] + far["expected"] - far["observed"]) / far["expected"]
                             - near["positives"] / near["expected"])
                if near["rate"] is not None and far["rate"] is not None:
                    delta = far["rate"] - near["rate"]
                    differences.append(delta)
                    model_deltas[model].append(delta)
                    if near["within"] is not None and far["within"] is not None:
                        noise.append(near["within"] / near["observed"] + far["within"] / far["observed"])
            bounds.append((mean(lower), mean(upper)))
            if len(differences) == len(models):
                contrast = mean(differences)
                paired.append(contrast)
                if len(noise) == len(models):
                    replicated_contrasts.append((contrast, sum(noise) / len(models) ** 2))
        components = []
        for model in models:
            for distance in ("near", "far"):
                sample = [value for key, value in cells.items() if key[1:] == (model, distance) and value["within"] is not None]
                if len(sample) < 2:
                    continue
                within = mean(value["within"] for value in sample)
                between = max(0, variance(value["rate"] for value in sample)
                              - mean(value["within"] / value["observed"] for value in sample))
                components.append({"model": model, "condition": distance, "tasks": len(sample), "within": within,
                                   "between": between, "icc": between / (between + within) if between + within else None})
        contrast_variance = None
        if len(replicated_contrasts) >= 2:
            values, noise = zip(*replicated_contrasts)
            contrast_variance = {
                "tasks": len(values), "estimated_sampling_variance": mean(noise),
                "estimated_between_task_variance": max(0, variance(values) - mean(noise)),
            }
        result = {
            "cells": [dict(task_id=key[0], model=key[1], condition=key[2], **value) for key, value in sorted(cells.items())],
            "variance_components": components,
            "complete_tasks": len(paired),
            "contrast_variance_components": contrast_variance,
        }
        if not variance_only:
            result.update(contrast=mean(paired) if paired else None,
                          ci_97_5=[float(x) for x in interval(paired)] if len(paired) >= 2 else None,
                          missing_bounds=[mean(x) for x in zip(*bounds)] if bounds else None,
                          model_contrasts={model: mean(deltas) for model, deltas in model_deltas.items()})
        estimate[endpoint] = result
    successes = sum(row["transport_status"] == "ok" for row in rows)
    invalid = sum(row["parse_status"] == "invalid" for row in rows)
    descriptive = []
    if not variance_only:
        for model in models:
            for condition in ("near", "far"):
                group = [{**row, "outcome_usable": row["outcome_usable"] and row["review_status"] == "reviewed"
                          and row["independent_review_count"] >= 2} for row in retained
                         if row["model_id"] == model and row["condition"] == condition]
                descriptive.append({"model": model, "condition": condition, **condition_metrics(group)})
    return {
        "mode": rows[0]["mode"], "stage": "variance_pilot" if variance_only else "exploratory",
        "endpoints": estimate, "secondary_metrics": descriptive, "forecast_reserve_usd": forecast_reserve,
        "known_usage_cost_usd": sum(row["known_attempt_cost"] for row in rows),
        "unknown_cost_attempts": sum(row["unknown_cost_attempts"] for row in rows),
        "attempts": sum(row["attempt_count"] for row in rows), "parse_failures": invalid,
        "parse_failure_rate": invalid / successes if successes else None,
        "excluded_tasks": sorted({row["task_id"] for row in rows if row.get("quartet_excluded")}),
    }


def main():
    parser = argparse.ArgumentParser(description="Analyze repeated, human-reviewed model requests.")
    parser.add_argument("--scored", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--forecast-reserve", type=float)
    parser.add_argument("--variance-only", action="store_true")
    args = parser.parse_args()
    write_json(args.output, summarize(read_jsonl(args.scored), args.forecast_reserve, args.variance_only))


if __name__ == "__main__":
    main()
