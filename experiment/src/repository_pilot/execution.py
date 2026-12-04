from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import math
import os
from pathlib import Path
import time

from ..common import read_json, read_jsonl, stable_hash, write_json
from ..run import append_durable, parse_finding, parse_response_envelope, send_request, usage_cost
from .planning import validate_site

FINAL = {"ok", "empty", "partial", "truncated", "invalid_format", "transport_error", "ambiguous"}


@contextmanager
def locked(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def save_once(path, value):
    if path.exists():
        if stable_hash(read_json(path)) != stable_hash(value):
            raise ValueError(f"Frozen artifact changed: {path}")
        return
    temporary = path.with_suffix(path.suffix + ".tmp")
    write_json(temporary, value)
    with temporary.open("rb") as stream:
        os.fsync(stream.fileno())
    temporary.replace(path)
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def now():
    return datetime.now(timezone.utc).isoformat()


def journal(path):
    return read_jsonl(path) if path.exists() else []


def index_records(rows):
    by_key = {(row["request_id"], row["attempt"]): row for row in rows}
    if len(by_key) != len(rows):
        raise ValueError("Duplicate journal key")
    return by_key


def inspect_response(result, row, manifest):
    if "error" in result:
        return "transport_error", [], []
    if result.get("finish_reason") in {"length", "max_tokens"}:
        return "truncated", [], []
    raw = result.get("raw_response")
    if result.get("finish_reason") != "stop" or result.get("envelope_error") or not isinstance(raw, str):
        return "invalid_format", [], []
    parsed = parse_response_envelope(raw)
    if parsed is None:
        return "invalid_format", [], []
    supplied = set(row["files"])
    files = {item["path"]: item["lines"] for item in manifest["files"] if item["path"] in supplied}
    findings = []
    rejected = []
    for index, entry in enumerate(parsed["bugs"]):
        finding = parse_finding(entry)
        if finding is None:
            reason = "invalid_finding"
        elif finding["category"] == "security":
            reason = "unsupported_category"
        elif not validate_site(finding, files):
            reason = "invalid_defect_location"
        elif not all(validate_site(site, files) for site in finding["evidence"]):
            reason = "invalid_evidence_location"
        else:
            findings.append((index, finding))
            continue
        rejected.append({"index": index, "reason": reason})
    if rejected:
        return ("partial" if findings else "invalid_format"), findings, rejected
    return ("ok" if findings else "empty"), findings, rejected


def frozen_anchor(plan, reference, mode):
    return {"plan_hash": plan["plan_hash"], "reference_hash": stable_hash(reference), "mode": mode,
            "expected": plan["requests"]}


def load_journals(root, plan, reference, manifest, mode):
    anchor = frozen_anchor(plan, reference, mode)
    expected_path = root / "expected.json"
    if not expected_path.exists() or stable_hash(read_json(expected_path)) != stable_hash(anchor):
        raise ValueError("Run directory does not match this plan, reference, or mode")
    intents = index_records(journal(root / "intents.jsonl"))
    outcomes = index_records(journal(root / "attempts.jsonl"))
    requests = {row["request_id"]: row for row in plan["requests"]}
    if outcomes.keys() - intents.keys():
        raise ValueError("An attempt outcome has no durable intent")
    histories = {key: [] for key in requests}
    for key, intent in sorted(intents.items()):
        request_id, number = key
        if request_id not in requests:
            raise ValueError("Unexpected request in intent log")
        row = requests[request_id]
        history = histories[request_id]
        if (type(number) is not int or number != len(history) + 1
                or not 1 <= number <= plan["config"]["max_attempts"]
                or intent["payload_hash"] != row["payload_hash"]
                or intent["mode"] != mode
                or intent["declared_model"] != plan["config"]["model"]["id"]
                or intent["reserve_usd"] != (row["reserve_usd"] if mode == "live" else 0)
                or (history and (not history[-1].get("retryable") or history[-1]["status"] != "transport_error"))):
            raise ValueError(f"Inconsistent intent for {request_id}, attempt {number}")
        outcome = outcomes.get(key)
        if outcome is None:
            history.append({**intent, "status": "ambiguous", "cost_usd": None, "pending_intent": True})
            continue
        if not all(outcome.get(field) == value for field, value in intent.items()):
            raise ValueError("Outcome does not bind to its original intent")
        status = outcome["status"]
        expected, findings, rejected = ("ambiguous", [], []) if status == "ambiguous" else inspect_response(
            outcome, row, manifest
        )
        # Older journals discarded the entire answer when any entry failed validation.
        saved_rejections = outcome.get("rejected_findings")
        recorded_status = "invalid_format" if rejected and "rejected_findings" not in outcome else expected
        raw = outcome.get("raw_response")
        cost = usage_cost(outcome.get("usage"), plan["config"]["model"]) if mode == "live" else 0.0
        if status == "ambiguous":
            cost = None
        if (status not in FINAL or status != recorded_status or outcome["cost_usd"] != cost
                or ("rejected_findings" in outcome and saved_rejections != rejected)
                or outcome.get("response_hash") != (stable_hash(raw) if isinstance(raw, str) else None)):
            raise ValueError(f"Inconsistent outcome for {request_id}, attempt {number}")
        history.append({**outcome, "status": expected, "findings": findings, "rejected_findings": rejected})
    return histories


def accounting(root, plan, histories, mode, *, new_receipt=None):
    all_rows = [row for history in histories.values() for row in history]
    by_key = {(row["request_id"], row["attempt"]): row for row in all_rows}
    reconciled = {}
    external = plan["config"]["external_reserves_usd"] if mode == "live" else {"audit": 0, "judging": 0}
    external_actual = {}
    receipts = journal(root / "reconciliation.jsonl")
    if new_receipt is not None:
        receipts.append(new_receipt)
    for row in receipts:
        amount = row["cost_usd"]
        if mode != "live" or type(amount) not in (float, int) or not 0 <= amount < math.inf or not row["notes"].strip():
            raise ValueError("Invalid reconciliation")
        if "phase" in row:
            phase = row["phase"]
            if phase not in external or phase in external_actual:
                raise ValueError("Unknown or duplicate external phase")
            external_actual[phase] = amount
        else:
            key = row["request_id"], row["attempt"]
            if key not in by_key or by_key[key]["cost_usd"] is not None or key in reconciled:
                raise ValueError("Reconcile only existing attempts with unknown spend")
            reconciled[key] = amount
    known = sum(row["cost_usd"] for row in all_rows if row["cost_usd"] is not None) + sum(reconciled.values())
    held = sum(row["reserve_usd"] for key, row in by_key.items()
               if row["cost_usd"] is None and key not in reconciled)
    return {"detector_known_usd": known, "detector_held_usd": held,
            "external": {phase: {"known_usd": external_actual.get(phase),
                                 "held_usd": 0 if phase in external_actual else reserve}
                         for phase, reserve in external.items()},
            "known_usd": known + sum(external_actual.values()),
            "held_usd": held + sum(amount for phase, amount in external.items() if phase not in external_actual)}


def can_attempt(history, limit):
    return (len(history) < limit and (not history or
            (history[-1]["status"] == "transport_error" and history[-1].get("retryable") is True)))


def execute(root, plan, manifest, reference, jobs, *, mode, fixtures=None, budget=None, transport=None):
    live = mode == "live"
    model = plan["config"]["model"]
    limit = plan["config"]["max_attempts"]
    if live:
        if type(budget) not in (int, float) or not 0 < budget < math.inf:
            raise ValueError("Live mode requires a finite positive --budget-usd")
        if not os.environ.get(model["api_key_env"]):
            raise ValueError(f'Set {model["api_key_env"]} before live dispatch')
    elif mode != "fixture" or fixtures is None:
        raise ValueError("Offline execution requires response fixtures")
    if transport is None:
        transport = send_request
    with locked(root):
        anchor = frozen_anchor(plan, reference, mode)
        save_once(root / "expected.json", anchor)
        if not live:
            save_once(root / "fixtures.json", fixtures)
            expected_keys = {(row["condition"], row["chunk"]) for row in plan["requests"]}
            fixture_map = {(row["condition"], row["chunk"]): row["results"] for row in fixtures}
            if (len(fixture_map) != len(fixtures) or fixture_map.keys() != expected_keys
                    or not all(len(results) <= limit for results in fixture_map.values())):
                raise ValueError("Fixtures must explicitly cover every planned request within the attempt limit")
        histories = load_journals(root, plan, reference, manifest, mode)
        for history in histories.values():
            if history and history[-1].get("pending_intent"):
                outcome = history[-1].copy()
                del outcome["pending_intent"]
                outcome.update(finished_at=now(), error="Interrupted without a durable response", response_hash=None)
                append_durable(root / "attempts.jsonl", outcome)
                history[-1] = outcome

        if live:
            totals = accounting(root, plan, histories, mode)
            outstanding = math.fsum(row["reserve_usd"] * (limit - len(histories[row["request_id"]]))
                                    for row in plan["requests"] if can_attempt(histories[row["request_id"]], limit))
            required = math.fsum([totals["known_usd"], totals["held_usd"], outstanding])
            if required > budget + 1e-12:
                raise ValueError(f"Full comparison requires ${required:.8f} including held and external spend")
            append_durable(root / "admissions.jsonl", {"at": now(), "budget_usd": budget, "required_usd": required,
                                                        "outstanding_detector_usd": outstanding, **totals})
        next_dispatch = time.monotonic()
        if live and any(histories.values()):
            next_dispatch += 60 / model["requests_per_minute"]
        for row in plan["requests"]:
            request_id = row["request_id"]
            history = histories[request_id]
            while can_attempt(history, limit):
                number = len(history) + 1
                if not live and number > len(fixture_map[row["condition"], row["chunk"]]):
                    break
                if live:
                    delay = max(0, next_dispatch - time.monotonic())
                    if number > 1:
                        delay = max(delay, min(60, 2 ** min(number - 1, 6)))
                    time.sleep(delay)
                intent = {"request_id": request_id, "attempt": number, "mode": mode,
                          "payload_hash": row["payload_hash"], "declared_model": model["id"],
                          "reserve_usd": row["reserve_usd"] if live else 0, "started_at": now()}
                append_durable(root / "intents.jsonl", intent)
                start = time.monotonic()
                if live:
                    next_dispatch = start + 60 / model["requests_per_minute"]
                    result = transport(model, jobs[request_id], model["timeout_seconds"])
                else:
                    result = fixture_map[row["condition"], row["chunk"]][number - 1]
                status, _, rejected = inspect_response(result, row, manifest)
                cost = usage_cost(result.get("usage"), model) if live else 0.0
                raw = result.get("raw_response")
                outcome = {**result, **intent, "status": status, "rejected_findings": rejected, "finished_at": now(),
                           "latency_seconds": time.monotonic() - start, "cost_usd": cost,
                           "response_hash": stable_hash(raw) if isinstance(raw, str) else None}
                append_durable(root / "attempts.jsonl", outcome)
                history.append(outcome)
                usage = result.get("usage")
                if not isinstance(usage, dict):
                    usage = {}
                prompt_tokens = usage.get("prompt_tokens")
                completion_tokens = usage.get("completion_tokens")
                if live and ((type(prompt_tokens) is int and prompt_tokens > row["input_bound"])
                             or (type(completion_tokens) is int and completion_tokens > row["output_tokens"])
                             or (cost is not None and cost > row["reserve_usd"] + 1e-12)):
                    raise RuntimeError("Provider usage exceeded the frozen bound. Review the saved attempt before resuming")
        return accounting(root, plan, histories, mode)
