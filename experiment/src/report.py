import argparse
from pathlib import Path

from experiment.src.common import read_json, read_jsonl


def display(value):
    return "pending" if value is None else f"{value:.4f}" if isinstance(value, float) else str(value)


def render_report(analysis, tasks=None, rendered=None, validation=None):
    lines = ["# Evidence relocation: exploratory outcome report", "", f"Scored artifact hash: `{analysis['scored_hash']}`.",
             f"Hierarchical bootstrap: {analysis['bootstrap_iterations']} resamples; seed {analysis['seed']}.", "",
             "These results describe the tested relocation of evidence and its absolute position. Confirmatory main-study analysis remains gated.", ""]
    if tasks is not None:
        counts = {}
        for task in tasks:
            counts[task["family"]] = counts.get(task["family"], 0) + 1
        lengths = [row["code_context_tokens"] for row in rendered]
        lines.extend(["## Candidate dataset validation", "",
                      f"Base tasks: {len(tasks)}; rendered contexts: {len(rendered)}; accepted: {sum(row['accepted'] for row in validation)}.",
                      "Families: " + ", ".join(f"{family}: {count}" for family, count in sorted(counts.items())) + ".",
                      f"Reference context lengths: {min(lengths)}–{max(lengths)} tokens." if lengths else "No rendered contexts.", "",
                      "| Task | Analyzer target reproduced | Witness tests | Accepted | Rejection reasons |",
                      "| --- | --- | --- | --- | --- |"])
        for row in validation:
            lines.append(f"| {row['task_id']} | {row['checks']['reference_analyzer']} | {row['checks']['witness_tests']} | {row['accepted']} | {'; '.join(row['reasons'])} |")
        lines.append("")
    for group in analysis["groups"]:
        family = f" / {group['family']}" if "family" in group else ""
        lines.extend([f"## {group['model_id']}{family} — {group['mode']}, repetition {group['repetition']}", ""])
        if group["mode"] == "mock":
            lines.extend(["**MOCK: integration artifacts only; no model performance conclusion.**", ""])
        lines.extend([f"Tasks: {group['tasks']}; templates: {group['templates']}; excluded quartets: {group['excluded_tasks']}; pending reviews: {group['pending_reviews']}.", "",
                      "| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |", "| --- | --- | --- | --- | --- | --- |"])
        for condition, metrics in group["conditions"].items():
            lines.append(f"| {condition} | {display(metrics['ordinary_recall'])} ({metrics['ordinary_n']}) | {display(metrics['strict_recall'])} ({metrics['strict_n']}) | {display(metrics['target_fpr'])} ({metrics['clean_n']}) | {display(metrics['target_presence_accuracy'])} | {display(metrics['target_presence_f1'])} |")
        lines.extend(["", "| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p | Holm p | Significant | Missing-outcome bounds |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"])
        for endpoint, result in group["comparisons"].items():
            decision = {True: "yes", False: "no", None: "unavailable"}[result.get("significant_at_0_05")]
            lines.append(f"| {endpoint} | {result['complete_pairs']} / {result['expected_pairs']} | {result['both_correct']} | {result['near_only']} | {result['far_only']} | {result['neither']} | {display(result['delta_far_minus_near'])} | {result['hierarchical_bootstrap_95_ci']} | {display(result['mcnemar_exact_p_exploratory'])} | {display(result.get('holm_adjusted_p'))} | {decision} | {result['missing_outcome_delta_bounds']} |")
        lines.extend(["", "For FPR, table entries represent a target false allegation rather than a correct answer.", "",
                      f"Transport failures: {group['transport_failures']}; missing requests: {group['missing_requests']}; invalid outputs: {group['invalid_outputs']} (rate {display(group['invalid_output_rate'])}).",
                      f"Estimated cost: {display(group['estimated_cost'])}; known estimate: {display(group['known_estimated_cost'])}; attempts with unknown cost: {group['unknown_cost_attempts']}.",
                      f"Mean total transport time/request: {display(group['mean_request_transport_seconds'])} seconds.",
                      f"Double-reviewed responses: {group['double_reviewed']}; exact annotation agreement: {display(group['review_agreement'])}.", ""])
        if group["exclusion_reasons"]:
            lines.extend(["Quartet exclusions: " + "; ".join(group["exclusion_reasons"]), ""])
    lines.extend(["## Limitations and remaining gates", ""] + [f"- {item}" for item in analysis["limitations"]])
    lines.extend(["", "Methods: [exact McNemar](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html); [main mixed-effects model reference](https://lme4.github.io/lme4/reference/glmer.html).", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--analysis", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--tasks")
    parser.add_argument("--rendered")
    parser.add_argument("--validation")
    args = parser.parse_args()
    if any((args.tasks, args.rendered, args.validation)) and not all((args.tasks, args.rendered, args.validation)):
        parser.error("Dataset report needs --tasks, --rendered, and --validation together")
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    dataset = [read_jsonl(path) for path in (args.tasks, args.rendered, args.validation)] if args.tasks else []
    target.write_text(render_report(read_json(args.analysis), *dataset), encoding="utf-8")


if __name__ == "__main__":
    main()
