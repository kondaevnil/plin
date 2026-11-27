import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import importlib.metadata
import json
import math
import os
from pathlib import Path
import random
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from experiment.src.common import read_json, read_jsonl, stable_hash, write_jsonl


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def append_durable(path, record):
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _normalize_lines(lines):
    """Models emit spans like [7, 8, 9, 10] and single lines like [5]; the schema wants [start, end]."""
    if isinstance(lines, list) and lines and all(type(x) is int for x in lines):
        return [min(lines), max(lines)]
    return lines


def parse_response_envelope(raw):
    text = raw.strip()
    if text.startswith("```"):
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1:]
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
        text = text.strip()
    try:
        response = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(response, dict) or set(response) != {"bugs"} or not isinstance(response["bugs"], list):
        return None
    return response


def parse_finding(bug):
    if not isinstance(bug, dict) or set(bug) != {"file", "symbol", "lines", "category", "explanation", "evidence"}:
        return None
    if not isinstance(bug["category"], str) or bug["category"] not in {"security", "structural_logic", "resource_management"}:
        return None
    if not isinstance(bug["explanation"], str) or not bug["explanation"].strip():
        return None
    if not isinstance(bug["evidence"], list):
        return None
    for site in [bug, *bug["evidence"]]:
        if not isinstance(site, dict) or not all(isinstance(site.get(key), str) and site[key] for key in ("file", "symbol")):
            return None
        site["lines"] = _normalize_lines(site.get("lines"))
        lines = site["lines"]
        if not isinstance(lines, list) or len(lines) != 2 or not all(type(line) is int and line > 0 for line in lines) or lines[0] > lines[1]:
            return None
    if any(set(site) != {"file", "symbol", "lines"} for site in bug["evidence"]):
        return None
    return bug


def parse_response(raw):
    response = parse_response_envelope(raw)
    if response is None or any(parse_finding(bug) is None for bug in response["bugs"]):
        return None
    return response


def send_request(model, payload, timeout):
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    request = urllib.request.Request(
        model["endpoint"], data=body,
        headers={"Authorization": "Bearer " + os.environ[model["api_key_env"]], "Content-Type": "application/json",
                 "User-Agent": "evidence-relocation-experiment/0.1", "Accept": "application/json"},
    )
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
            text = response.read().decode("utf-8")
            request_id = response.headers.get("x-request-id")
    except urllib.error.HTTPError as error:
        return {"error": "HTTP " + str(error.code), "retryable": error.code in {408, 429, 500, 502, 503, 504}}
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return {"error": type(error).__name__, "retryable": True}
    try:
        envelope = json.loads(text)
        choice = envelope["choices"][0]
        return {"raw_response": choice["message"]["content"], "finish_reason": choice.get("finish_reason"),
                "usage": envelope.get("usage", {}), "provider_request_id": request_id or envelope.get("id"),
                "resolved_model_id": envelope.get("model"), "service_tier": envelope.get("service_tier")}
    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        return {"raw_response": text, "finish_reason": None, "usage": {}, "provider_request_id": request_id,
                "envelope_error": True}


def prepare_jobs(rendered, validation, config, prompt, mode):
    if not rendered or len({row["variant_id"] for row in rendered}) != len(rendered):
        raise ValueError("Rendered variants must be nonempty with unique IDs")
    for row in rendered:
        if row["context_hash"] != stable_hash(row["context"]):
            raise ValueError("Rendered context hash mismatch")
        if row["condition"] not in {"near", "far"} or row["label"] not in {"buggy", "clean"}:
            raise ValueError("Unknown variant condition or label")
    models = config["models"]
    if not models or len({model["model_id"] for model in models}) != len(models):
        raise ValueError("Models must have unique IDs")
    for key in ("concurrency", "requests_per_minute", "repetitions"):
        if type(config.get(key)) is not int or config[key] < 1:
            raise ValueError(key + " must be a positive integer")
    if type(config.get("max_retries")) is not int or config["max_retries"] < 0:
        raise ValueError("max_retries must be a nonnegative integer")
    for key in ("retry_backoff_seconds", "timeout_seconds", "max_cost_usd"):
        value = config.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(key + " must be positive and finite")
    if mode == "live":
        prior_spend = config.get("prior_spend_usd", 0)
        if type(prior_spend) not in (int, float) or not math.isfinite(prior_spend) or prior_spend < 0:
            raise ValueError("prior_spend_usd must be nonnegative and finite")
        independent_review = config.get("require_independent_source_review", False)
        if type(independent_review) is not bool:
            raise ValueError("require_independent_source_review must be boolean")
        review_model = config.get("automated_source_review_model")
        if review_model is not None and (
            not isinstance(review_model, str) or not review_model.strip()
            or review_model in {model["model_id"] for model in models}
            or independent_review
        ):
            raise ValueError("Automated review requires a separate reviewer model and a single review policy")
        accepted = {row["task_id"]: row for row in validation}
        for row in rendered:
            check = accepted.get(row["task_id"], {})
            if check.get("accepted") is not True or check.get("rendered_hashes", {}).get(row["variant_id"]) != row["context_hash"]:
                raise ValueError("Live inference requires accepted validation bound to every rendered context")
            if independent_review and (
                check.get("checks", {}).get("independent_review") is not True or not check.get("review_record_hash")
            ):
                raise ValueError("Live inference requires a hash-bound independent source review for every task")
            if review_model and (
                check.get("reviewer_type") != "automated" or check.get("reviewer_model") != review_model
                or check.get("checks", {}).get("automated_source_review") is not True
                or not check.get("review_record_hash")
            ):
                raise ValueError("Live inference requires a hash-bound automated source review for every task")
    dataset_hash = stable_hash(rendered)
    prompt_hash = stable_hash(prompt)
    run_hash = stable_hash({"dataset": dataset_hash, "prompt": prompt_hash, "config": config, "mode": mode})
    jobs = []
    for model in models:
        settings = model["settings"]
        allowed = {"max_tokens", "max_completion_tokens", "temperature", "top_p", "seed", "reasoning_effort", "thinking"}
        if set(settings) - allowed or ("max_tokens" in settings) == ("max_completion_tokens" in settings):
            raise ValueError("Settings require one output cap and only supported decoding fields")
        thinking = settings.get("thinking")
        if thinking is not None and (not isinstance(thinking, dict) or thinking.get("type") not in {"enabled", "disabled", "low", "high", "max"}):
            raise ValueError("thinking must be an object with type enabled, disabled, low, high, or max")
        output_tokens = settings.get("max_tokens", settings.get("max_completion_tokens"))
        if type(output_tokens) is not int or output_tokens < 1:
            raise ValueError("Output token cap must be a positive integer")
        encoding = None
        if mode == "live":
            endpoint = urllib.parse.urlsplit(model["endpoint"])
            if endpoint.scheme != "https" or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query:
                raise ValueError("Live endpoint must be HTTPS without credentials or query parameters")
            if model.get("verified") is not True or not model.get("verified_at"):
                raise ValueError("Verify access, exact model, settings and prices before live inference")
            price_fields = {"input_usd_per_million", "output_usd_per_million"}
            price_fields.update(key for key in ("cached_input_usd_per_million", "cache_write_usd_per_million") if key in model)
            for key in price_fields:
                value = model.get(key)
                if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                    raise ValueError("Live token prices must be positive and finite")
            if not os.environ.get(model["api_key_env"]):
                raise ValueError("Missing configured API key environment variable")
            import tiktoken
            revision = "tiktoken==" + importlib.metadata.version("tiktoken")
            if model["tokenizer"]["revision"] != revision:
                raise ValueError("Native tokenizer revision does not match installed version")
            encoding = tiktoken.get_encoding(model["tokenizer"]["encoding"])
        for row in rendered:
            payload = {"model": model["model_id"], "messages": [{"role": "system", "content": prompt},
                       {"role": "user", "content": row["context"]}], **settings}
            native_tokens = len(encoding.encode(prompt)) + len(encoding.encode(row["context"])) if encoding else None
            # Provider message framing differs; reserve a conservative allowance rather than call this exact usage.
            input_bound = native_tokens + 256 if native_tokens is not None else None
            reserved = 0
            if mode == "live":
                input_price = max(model["input_usd_per_million"],
                                  model.get("cached_input_usd_per_million", 0),
                                  model.get("cache_write_usd_per_million", 0))
                reserved = (input_bound * input_price + output_tokens * model["output_usd_per_million"]) / 1_000_000
            for repetition in range(config["repetitions"]):
                request_id = stable_hash([run_hash, row["variant_id"], model["model_id"], repetition])
                jobs.append({"request_id": request_id, "row": row, "model": model, "payload": payload,
                             "repetition": repetition, "reserved_cost": reserved, "native_tokens": native_tokens,
                             "dataset_hash": dataset_hash, "prompt_hash": prompt_hash, "run_hash": run_hash})
    random.Random(config.get("seed", 0)).shuffle(jobs)
    return jobs


def usage_cost(usage, model):
    if not isinstance(usage, dict) or not all(
        type(usage.get(key)) is int and usage[key] >= 0 for key in ("prompt_tokens", "completion_tokens")
    ):
        return None
    details = usage.get("prompt_tokens_details")
    if not isinstance(details, dict):
        details = {}
    prompt_tokens = usage["prompt_tokens"]
    cached = details.get("cached_tokens", 0) if "cached_input_usd_per_million" in model else 0
    written = details.get("cache_write_tokens", 0) if "cache_write_usd_per_million" in model else 0
    if any(type(value) is not int or value < 0 for value in (cached, written)) or cached + written > prompt_tokens:
        return None
    return (
        (prompt_tokens - cached - written) * model["input_usd_per_million"]
        + cached * model.get("cached_input_usd_per_million", 0)
        + written * model.get("cache_write_usd_per_million", 0)
        + usage["completion_tokens"] * model["output_usd_per_million"]
    ) / 1_000_000


def run_experiment(rendered_path, validation_path, models_path, prompt_path, output_path, mode="mock", *, task_ids=None):
    if mode not in {"mock", "live"}:
        raise ValueError("mode must be mock or live")
    rendered = read_jsonl(rendered_path)
    validation = read_jsonl(validation_path) if validation_path else []
    config = read_json(models_path)
    prompt = Path(prompt_path).read_text(encoding="utf-8")
    jobs = prepare_jobs(rendered, validation, config, prompt, mode)
    if task_ids is not None and (not task_ids or set(task_ids) - {row["task_id"] for row in rendered}):
        raise ValueError("Pilot task IDs must be present in the full run plan")
    target = Path(output_path)
    previous = read_jsonl(target) if target.exists() else []
    journal_path = target.with_name(target.name + ".intents.jsonl")
    intents = read_jsonl(journal_path) if journal_path.exists() else []
    recorded = {(row["request_id"], row["attempt"]) for row in previous}
    if any((intent["request_id"], intent["attempt"]) not in recorded for intent in intents):
        raise ValueError("Unresolved in-flight attempt: reconcile provider billing/outcome before resuming; do not delete the intent blindly")
    if any(row.get("run_hash") != jobs[0]["run_hash"] for row in previous):
        raise ValueError("Output belongs to a different dataset, prompt, model configuration or mode")
    attempts = {}
    complete = set()
    for row in previous:
        attempts[row["request_id"]] = max(attempts.get(row["request_id"], 0), row["attempt"])
        if row["transport_status"] == "ok" or row.get("terminal"):
            complete.add(row["request_id"])
    pending = [job for job in jobs if job["request_id"] not in complete]
    max_attempts = config["max_retries"] + 1
    prior_spend = config.get("prior_spend_usd", 0) if mode == "live" else 0
    prior_reserved = prior_spend + sum(max(row.get("reserved_cost_usd", 0), row.get("cost_estimate") or 0)
                                       for row in previous)
    future_reserved = sum(job["reserved_cost"] * max(0, max_attempts - attempts.get(job["request_id"], 0)) for job in pending)
    if prior_reserved + future_reserved > config["max_cost_usd"]:
        raise ValueError("Preflight worst-case cost including retries exceeds max_cost_usd")
    if mode == "live":
        print(f"Combined reserve including retries: ${prior_reserved + future_reserved:.4f} "
              f"of ${config['max_cost_usd']:.2f}", flush=True)
    if task_ids is not None:
        selected = set(task_ids)
        pending = [job for job in pending if job["row"]["task_id"] in selected]
    target.parent.mkdir(parents=True, exist_ok=True)
    expected = []
    for job in jobs:
        row = job["row"]
        record = {key: row[key] for key in ("task_id", "variant_id", "condition", "label", "template_id", "family", "category", "context_hash")}
        record.update({"request_id": job["request_id"], "model_id": job["model"]["model_id"],
                       "repetition": job["repetition"], "dataset_hash": job["dataset_hash"],
                       "prompt_hash": job["prompt_hash"], "run_hash": job["run_hash"],
                       "payload_hash": stable_hash(job["payload"]), "mode": mode})
        expected.append(record)
    expected_path = target.with_name(target.name + ".expected.jsonl")
    if expected_path.exists():
        if read_jsonl(expected_path) != expected:
            raise ValueError("Expected-request manifest belongs to a different plan")
    else:
        write_jsonl(expected_path, expected)
        descriptor = os.open(expected_path, os.O_RDWR)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    lock = threading.Lock()
    dispatch_halted = threading.Event()
    next_start = [0.0]

    def execute(job):
        row, model = job["row"], job["model"]
        for attempt in range(attempts.get(job["request_id"], 0) + 1, max_attempts + 1):
            if dispatch_halted.is_set():
                return
            if mode == "live":
                with lock:
                    delay = max(0, next_start[0] - time.monotonic())
                    next_start[0] = max(time.monotonic(), next_start[0]) + 60 / config["requests_per_minute"]
                if delay:
                    time.sleep(delay)
            started = time.monotonic()
            timestamp = datetime.now(timezone.utc).isoformat()
            with lock:
                if dispatch_halted.is_set():
                    return
                append_durable(journal_path, {"request_id": job["request_id"], "attempt": attempt,
                                            "run_hash": job["run_hash"], "reserved_cost_usd": job["reserved_cost"],
                                            "payload_hash": stable_hash(job["payload"]), "timestamp": timestamp})
            result = send_request(model, job["payload"], config["timeout_seconds"]) if mode == "live" else {
                "raw_response": '{"bugs": []}', "finish_reason": "mock", "usage": {}, "provider_request_id": None}
            raw = result.get("raw_response", "")
            if not isinstance(raw, str):
                raw = json.dumps(raw)
            failed = "error" in result
            retry = failed and result.get("retryable", False) and attempt < max_attempts
            usage = result.get("usage", {})
            actual_cost = 0 if mode == "mock" else usage_cost(usage, model)
            record = {key: row[key] for key in ("task_id", "variant_id", "condition", "label", "template_id", "family", "category", "context_hash")}
            record.update({"request_id": job["request_id"], "attempt": attempt, "model_id": model["model_id"],
                           "repetition": job["repetition"], "payload_hash": stable_hash(job["payload"]),
                           "dataset_hash": job["dataset_hash"], "prompt_hash": job["prompt_hash"], "run_hash": job["run_hash"],
                           "settings": model["settings"], "endpoint": model.get("endpoint"), "timestamp": timestamp,
                           "latency_seconds": time.monotonic() - started, "usage": usage, "raw_response": raw,
                           "finish_reason": result.get("finish_reason"), "provider_request_id": result.get("provider_request_id"),
                           "resolved_model_id": result.get("resolved_model_id"),
                           "transport_status": "error" if failed else "ok", "parse_status": "not_attempted" if failed else (
                               "ok" if not result.get("envelope_error") and parse_response(raw) is not None else "invalid"),
                           "error": result.get("error"), "cost_estimate": actual_cost,
                           "reserved_cost_usd": job["reserved_cost"], "native_input_tokens": job["native_tokens"],
                           "native_tokenizer": model.get("tokenizer"), "input_token_overhead_allowance": 256 if mode == "live" else None,
                           "terminal": not retry, "mode": mode})
            with lock:
                append_durable(target, record)
                if actual_cost is not None and actual_cost > job["reserved_cost"]:
                    dispatch_halted.set()
                    raise ValueError("Observed usage exceeded the per-attempt reservation. Reconcile costs before resuming.")
            if not retry:
                return
            time.sleep(config["retry_backoff_seconds"] * 2 ** (attempt - 1))

    with ThreadPoolExecutor(max_workers=config["concurrency"]) as pool:
        list(pool.map(execute, pending))
    return read_jsonl(target) if target.exists() else []


def main():
    parser = argparse.ArgumentParser(description="Single-shot inference with offline mock mode and gated live execution")
    parser.add_argument("--rendered", required=True)
    parser.add_argument("--validation")
    parser.add_argument("--models", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--mode", choices=("mock", "live"), default="mock")
    parser.add_argument("--task-id", action="append",
                        help="Run only this task's requests while retaining the full plan and budget. May repeat.")
    args = parser.parse_args()
    rows = run_experiment(args.rendered, args.validation, args.models, args.prompt, args.output, args.mode,
                          task_ids=args.task_id)
    print(json.dumps({"attempts": len(rows), "logical_requests": len({row["request_id"] for row in rows}), "mode": args.mode}))


if __name__ == "__main__":
    main()
