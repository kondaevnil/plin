import argparse
from itertools import product

import numpy as np
from scipy.stats import t

from .common import read_json, write_json


def interval(contrasts, alpha=0.025):
    values = np.asarray(contrasts, dtype=float)
    n = values.shape[-1]
    if n < 2:
        raise ValueError("At least two independent tasks are needed")
    estimate = values.mean(axis=-1)
    half_width = t.ppf(1 - alpha / 2, n - 1) * values.std(axis=-1, ddof=1) / np.sqrt(n)
    return estimate - half_width, estimate + half_width


def simulate(n, k, models, near_rate, effect, baseline_sd, contrast_sd, simulations, rng):
    if n < 2 or min(k, models, simulations) < 1:
        raise ValueError("Use at least two tasks and positive repeats, models and simulations")
    if not all(0 <= p <= 1 for p in (
        near_rate - baseline_sd, near_rate + baseline_sd,
        near_rate + effect - baseline_sd - contrast_sd,
        near_rate + effect + baseline_sd + contrast_sd,
    )) or min(baseline_sd, contrast_sd) < 0:
        raise ValueError("Random-effect support must be inside [0, 1]")
    shape = (simulations, n)
    near = near_rate + baseline_sd * rng.choice([-1, 1], size=shape)
    far = near + effect + contrast_sd * rng.choice([-1, 1], size=shape)
    # Conditional rates are shared across models, so extra models do not create independent tasks.
    contrast = (rng.binomial(k * models, far) - rng.binomial(k * models, near)) / (k * models)
    lower, upper = interval(contrast)
    reject = (lower > 0) | (upper < 0)
    power = float(reject.mean())
    return {
        "rejection_rate": power,
        "monte_carlo_se": float(np.sqrt(power * (1 - power) / simulations)),
        "mean_ci_width": float((upper - lower).mean()),
        "coverage": float(((lower <= effect) & (effect <= upper)).mean()),
        "between_task_contrast_variance": contrast_sd ** 2,
        "within_task_contrast_variance_bound": 0.5 / (k * models),
    }


def grid(config):
    rng = np.random.default_rng(config["seed"])
    costs = config["cost_per_task_repeat"]
    attempts = config["attempts_per_request"]
    rows = []
    for n, k in product(config["tasks"], config["repeats"]):
        endpoints = {}
        for name, scenario in config["endpoints"].items():
            parameters = dict(n=n, k=k, models=config["models"], simulations=config["simulations"],
                              rng=rng, **scenario)
            alternative = simulate(**parameters)
            null = simulate(**{**parameters, "effect": 0})
            endpoints[name] = {"alternative": alternative, "null": null}
        rows.append({"tasks": n, "repeats": k, "cost_usd": n * k * costs * attempts,
                     "endpoints": endpoints})
    return rows


def main():
    parser = argparse.ArgumentParser(description="Simulate task-cluster inference under specified assumptions.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    config = read_json(args.config)
    write_json(args.output, {"assumptions": config, "grid": grid(config)})


if __name__ == "__main__":
    main()
