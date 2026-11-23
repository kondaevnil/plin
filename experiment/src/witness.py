"""Run template witness scripts against materialized task sources.

Witness tests are part of mechanical acceptance (DEVIATIONS.md item 2): the
buggy source must produce the expected failing outcome and the clean source
the expected passing outcome. Scripts stub network/shell modules; nothing
external executes. One subprocess per label with a hard timeout."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from experiment.src.common import read_jsonl, write_jsonl


def _outcome_matches(outcome, expectation, stdout):
    mode = expectation.get("mode", "equals")
    if mode == "equals":
        return outcome == expectation["value"]
    if mode == "contains":
        return expectation["value"] in stdout
    raise ValueError(f"Unknown expectation mode {mode}")


def normalize_expectation(expectation):
    """Allow {"equals": "..."} / {"contains": "..."} shorthand in templates."""
    if "equals" in expectation:
        return {"mode": "equals", "value": expectation["equals"]}
    if "contains" in expectation:
        return {"mode": "contains", "value": expectation["contains"]}
    return expectation


def run_witness(task, python_executable=None, timeout=60):
    spec = task["witness"]
    results = {}
    for label in ("buggy", "clean"):
        with tempfile.TemporaryDirectory(prefix=f"witness-{label}-") as directory:
            root = Path(directory)
            for name, text in task["sources"][label].items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            (root / "witness_main.py").write_text(spec["script"], encoding="utf-8")
            executable = python_executable or sys.executable
            try:
                completed = subprocess.run([executable, "witness_main.py"], cwd=root,
                                           capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                results[label] = {"passed": False, "reason": "timeout"}
                continue
            stdout = completed.stdout.strip()
            expectation = normalize_expectation(spec[f"{label}_expect"])
            outcome = stdout.splitlines()[-1] if stdout else ""
            passed = completed.returncode == 0 and _outcome_matches(outcome, expectation, stdout)
            results[label] = {"passed": passed, "stdout_tail": stdout[-200:], "outcome": outcome}
    results["passed"] = all(results[label]["passed"] for label in ("buggy", "clean"))
    return results


def run_witnesses(tasks, output):
    records = []
    for task in tasks:
        if "witness" not in task:
            continue
        results = run_witness(task)
        records.append({"task_id": task["task_id"], "witness_passed": results.pop("passed"), "labels": results})
    write_jsonl(output, records)
    return records


def main():
    parser = argparse.ArgumentParser(description="Execute witness scripts for candidate tasks.")
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    records = run_witnesses(read_jsonl(args.tasks), args.output)
    failed = [record["task_id"] for record in records if not record["witness_passed"]]
    print(f"witness records: {len(records)}; failing: {failed if failed else 'none'}")


if __name__ == "__main__":
    main()
