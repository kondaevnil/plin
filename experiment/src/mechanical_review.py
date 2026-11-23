"""Mechanical adjudication of model responses (DEVIATIONS.md item 3).

Produces contract-conformant adjudications from parsed responses plus task
annotations. No text-based semantics are judged: detection is a location match
against annotated sites within a line window plus a category match; the strict
field is a mechanical proxy (detection plus an evidence citation of the other
fragment) and is NOT the protocol's human-adjudicated strict endpoint.
Distractors are analyzer-verified clean for scoped rules, so any non-target
finding on clean tasks, and any non-target location elsewhere, counts as a
false finding under the same scope."""
import argparse
import json

from experiment.src.common import read_jsonl, stable_hash, write_jsonl
from experiment.src.run import parse_response


def site_matches(bug, site, window):
    if bug["file"] != site["file"]:
        return False
    low, high = site["lines"][0], site["lines"][-1]
    start, end = bug["lines"]
    return start <= high + window and end >= low - window


def target_match(bugs, category, annotation, window):
    sites = [annotation["defect_site"], annotation["evidence_site"]]
    for bug in bugs:
        if bug["category"] != category:
            continue
        for site in sites:
            if site_matches(bug, site, window):
                return bug
    return None


def annotation_category(annotation):
    return annotation["category"]


def cites_other_fragment(bug, annotation):
    other_files = {annotation["defect_site"]["file"], annotation["evidence_site"]["file"]} - {bug["file"]}
    return any(site.get("file") in other_files for site in bug.get("evidence", []))


def adjudicate(bugs, label, category, annotation, window):
    match = target_match(bugs, category, annotation, window)
    if label == "buggy":
        return {
            "reviewer": "mechanical_v1",
            "reviewer_type": "mechanical",
            "target_detected": match is not None,
            "strict_detected": match is not None and cites_other_fragment(match, annotation),
            "target_false_positive": None,
            "evidence_cited": match is not None and cites_other_fragment(match, annotation),
            "valid_unrelated_findings": 0,
            "false_findings": len(bugs) - (1 if match else 0),
            "notes": "mechanical_v1: location+category match; strict is a citation proxy",
        }
    return {
        "reviewer": "mechanical_v1",
        "reviewer_type": "mechanical",
        "target_detected": None,
        "strict_detected": None,
        "target_false_positive": match is not None,
        "evidence_cited": match is not None and cites_other_fragment(match, annotation),
        "valid_unrelated_findings": 0,
        "false_findings": len(bugs),
        "notes": "mechanical_v1: clean scope; every finding is a false allegation",
    }


def mechanical_adjudications(requests, tasks, window=3):
    annotations = {task["task_id"]: (task["category"], task["annotation"]) for task in tasks}
    records = []
    for row in requests:
        annotation = annotations.get(row["task_id"])
        if annotation is None:
            raise ValueError(f"Request references unknown task {row['task_id']}")
        if row.get("transport_status") != "ok":
            continue
        bugs = parse_response(row.get("raw_response", ""))
        if bugs is None:
            continue  # parse_status in the requests file was recorded by the run-time parser; this reviewer re-parses
        category, annotation = annotation
        record = adjudicate(bugs["bugs"], row["label"], category, annotation, window)
        record["request_id"] = row["request_id"]
        records.append(record)
    return records


def main():
    parser = argparse.ArgumentParser(description="Mechanical adjudication from parsed responses and annotations.")
    parser.add_argument("--requests", required=True)
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--window", type=int, default=3)
    args = parser.parse_args()
    records = mechanical_adjudications(read_jsonl(args.requests), read_jsonl(args.tasks), args.window)
    write_jsonl(args.output, records)
    print(json.dumps({"mechanical_adjudications": len(records), "scoring_hash": stable_hash(records)}))


if __name__ == "__main__":
    main()
