import argparse
import csv
from pathlib import Path
from collections import defaultdict

from experiment.src.common import read_jsonl, write_jsonl


REVIEW_FIELDS = ("target_detected", "strict_detected", "target_false_positive", "evidence_cited", "valid_unrelated_findings", "false_findings")


def score_requests(requests, adjudications, expected=()):
    attempts = defaultdict(list)
    for row in requests:
        attempts[row["request_id"]].append(row)
    reviews = defaultdict(list)
    for row in adjudications:
        if not row.get("reviewer"):
            raise ValueError("Every adjudication needs a reviewer")
        for field in REVIEW_FIELDS:
            value = row.get(field)
            if field.endswith("findings"):
                valid = value is None or (type(value) is int and value >= 0)
            else:
                valid = value is None or type(value) is bool
            if not valid:
                raise ValueError(f"Invalid adjudication field {field}")
        if row.get("strict_detected") is True and row.get("target_detected") is not True:
            raise ValueError("Strict detection requires ordinary target detection")
        if row.get("exclude_quartet") is not None and type(row["exclude_quartet"]) is not bool:
            raise ValueError("exclude_quartet must be boolean")
        if row.get("exclude_quartet") is True and not row.get("exclusion_reason", "").strip():
            raise ValueError("Quartet exclusion needs a reason")
        if any(item["reviewer"] == row["reviewer"] and item.get("adjudicator", False) == row.get("adjudicator", False) for item in reviews[row["request_id"]]):
            raise ValueError("Duplicate review from the same reviewer")
        reviews[row["request_id"]].append(row)
    expected_by_id = {row["request_id"]: row for row in expected}
    unknown = set(reviews) - (set(attempts) | set(expected_by_id))
    if unknown:
        raise ValueError(f"Adjudications refer to unknown requests: {sorted(unknown)}")
    scored = []
    for request_id in sorted(set(attempts) | set(expected_by_id)):
        history = sorted(attempts[request_id], key=lambda row: row["attempt"])
        completed = [row for row in history if row["transport_status"] == "ok"]
        if len(completed) > 1:
            raise ValueError(f"Multiple completed responses for {request_id}")
        row = dict(completed[0] if completed else history[-1] if history else expected_by_id[request_id])
        if not history:
            row.update(transport_status="missing", parse_status="not_attempted")
            row.pop("raw_response", None)
        row["attempt_count"] = len(history)
        row["known_attempt_cost"] = sum(item["cost_estimate"] for item in history if item.get("cost_estimate") is not None)
        row["unknown_cost_attempts"] = sum(item.get("cost_estimate") is None for item in history)
        row["attempt_cost"] = row["known_attempt_cost"] if not row["unknown_cost_attempts"] else None
        row["attempt_latency_seconds"] = sum(item.get("latency_seconds") or 0 for item in history)
        row.setdefault("transport_status", "missing")
        row.setdefault("parse_status", "not_attempted")
        candidates = reviews[request_id]
        resolved = [item for item in candidates if item.get("adjudicator") is True]
        if len(resolved) > 1:
            raise ValueError(f"Multiple final adjudications for {request_id}")
        selected = resolved or candidates
        signatures = {tuple(item.get(field) for field in REVIEW_FIELDS) for item in selected}
        disagreement = len(signatures) > 1
        values = {field: selected[0].get(field) if selected and not disagreement else None for field in REVIEW_FIELDS}
        if row["label"] == "buggy" and values["target_false_positive"] is True:
            raise ValueError("Target false-positive annotation belongs to clean cases")
        row.update(values)
        required = ("target_detected", "strict_detected") if row["label"] == "buggy" else ("target_false_positive",)
        required += ("valid_unrelated_findings", "false_findings", "evidence_cited")
        pending = not selected or any(values[field] is None for field in required)
        row["review_status"] = "disagreement" if disagreement else "pending" if pending else "reviewed"
        row["reviewers"] = sorted({item["reviewer"] for item in candidates})
        row["review_count"] = len(row["reviewers"])
        row["independent_review_count"] = len({item["reviewer"] for item in candidates if not item.get("adjudicator")})
        row["review_disagreement"] = len({tuple(item.get(field) for field in REVIEW_FIELDS) for item in candidates}) > 1
        row["adjudicated"] = bool(resolved)
        row["outcome_usable"] = row["transport_status"] == "ok" and row["parse_status"] == "ok" and not disagreement
        scored.append(row)
    exclusions = defaultdict(set)
    for row in scored:
        for annotation in reviews[row["request_id"]]:
            if annotation.get("exclude_quartet") is True:
                exclusions[(row.get("dataset_hash"), row["task_id"])].add(annotation["exclusion_reason"])
    for row in scored:
        reasons = exclusions[(row.get("dataset_hash"), row["task_id"])]
        row["quartet_excluded"] = bool(reasons)
        row["exclusion_reasons"] = sorted(reasons)
        row["outcome_usable"] = row["outcome_usable"] and not reasons
    return scored


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--requests", required=True)
    parser.add_argument("--adjudications", required=True)
    parser.add_argument("--expected")
    parser.add_argument("--output", required=True)
    parser.add_argument("--review-queue")
    parser.add_argument("--review-csv", help="Blind labeling sheet for usable responses")
    args = parser.parse_args()
    rows = score_requests(read_jsonl(args.requests), read_jsonl(args.adjudications), read_jsonl(args.expected) if args.expected else ())
    write_jsonl(args.output, rows)
    if args.review_csv:
        target = Path(args.review_csv)
        target.parent.mkdir(parents=True, exist_ok=True)
        fields = ["request_id", "raw_response", "reviewer", *REVIEW_FIELDS, "notes"]
        with target.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for row in rows:
                if row["transport_status"] == "ok" and row["parse_status"] == "ok":
                    writer.writerow({"request_id": row["request_id"], "raw_response": row["raw_response"]})
    if args.review_queue:
        write_jsonl(args.review_queue, [dict(request_id=row["request_id"], raw_response=row.get("raw_response"), reviewer="", notes="", **dict.fromkeys(REVIEW_FIELDS)) for row in rows])


if __name__ == "__main__":
    main()
