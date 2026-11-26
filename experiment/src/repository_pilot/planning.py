import hashlib
import math
from pathlib import PurePosixPath
import re
import subprocess
from urllib.parse import urlsplit

import tiktoken

from ..common import stable_hash
from ..serialize import reference_tokenizer

CONDITIONS = ("A", "B1", "B2", "C", "A2")
REVISION = 1
CONFIG_KEYS = {"model", "order_seeds", "dispatch_seed", "output_tokens", "chunk_input_tokens",
               "input_headroom_tokens", "max_attempts", "external_reserves_usd"}
MODEL_KEYS = {"id", "endpoint", "api_key_env", "context_window", "max_input_tokens", "max_output_tokens",
              "requests_per_minute", "timeout_seconds", "input_usd_per_million", "output_usd_per_million", "settings"}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def safe_path(path):
    candidate = PurePosixPath(path)
    return (path == candidate.as_posix() and path != "." and not candidate.is_absolute()
            and ".." not in candidate.parts and not any(ord(char) < 32 for char in path))


def line_count(source):
    return len(re.findall(r"\r\n|\r|\n", source)) + int(bool(source) and not source.endswith(("\n", "\r")))


def file_record(path, source):
    if not safe_path(path):
        raise ValueError(f"Invalid source path: {path!r}")
    data = source.encode("utf-8")
    return {"path": path, "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data), "lines": line_count(source)}


def prepare_corpus(repo, spec):
    commit = spec["commit"]
    if (not spec["roots"] or not all(safe_path(path) for path in [*spec["roots"], *spec["exclude"]])
            or not spec["url"].strip() or urlsplit(spec["browse_url"]).scheme != "https"):
        raise ValueError("Invalid snapshot source or inclusion rules")
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or git(repo, "cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("The snapshot must be a full Git commit SHA")
    paths = {}
    for record in git(repo, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if not record:
            continue
        header, raw_path = record.split(b"\t", 1)
        mode, kind, blob = header.decode().split()
        path = raw_path.decode("utf-8")
        if (not path.endswith(".py") or not any(path.startswith(root + "/") for root in spec["roots"])
                or any(path == excluded or path.startswith(excluded + "/") for excluded in spec["exclude"])):
            continue
        if mode not in {"100644", "100755"} or kind != "blob":
            raise ValueError(f"Selected source is not a regular Git blob: {path}")
        paths[path] = git(repo, "cat-file", "blob", blob).decode("utf-8")
    if not paths:
        raise ValueError("The inclusion rules selected no Python files")
    manifest = {"revision": REVISION, "snapshot": spec,
                "files": [file_record(path, paths[path]) for path in sorted(paths)]}
    return manifest, paths


def require_corpus(manifest, sources):
    expected = [file_record(path, sources[path]) for path in sorted(sources)]
    if not expected or manifest["revision"] != REVISION or manifest["files"] != expected:
        raise ValueError("Source bytes do not match the corpus manifest")


def source_block(path, source):
    # The byte count defines the frame even when the source contains its own delimiter.
    return (f"File {path} | original lines 1-{line_count(source)} | "
            f"UTF-8 bytes {len(source.encode('utf-8'))}\n{source}\nEnd file\n\n")


def validate_config(config):
    model = config["model"]
    if (set(config) - {"external_estimates"} != CONFIG_KEYS
            or set(model) - {"tokenizer", "cached_input_usd_per_million"} != MODEL_KEYS):
        raise ValueError("Unexpected or missing config keys. Credentials are read from the environment")
    if model.get("tokenizer", "cl100k_base") not in {"cl100k_base", "o200k_base"}:
        raise ValueError("Use a supported model tokenizer")
    endpoint = urlsplit(model["endpoint"])
    if (endpoint.scheme != "https" or not endpoint.hostname or endpoint.username or endpoint.password
            or endpoint.query or endpoint.fragment or not endpoint.path.endswith("/chat/completions")):
        raise ValueError("Use a credential-free HTTPS Chat Completions endpoint")
    if not model["id"].strip() or not re.fullmatch(r"[A-Z][A-Z0-9_]*", model["api_key_env"]):
        raise ValueError("Specify the model ID and the credential environment variable name")
    for key in ("context_window", "max_input_tokens", "max_output_tokens", "requests_per_minute", "timeout_seconds"):
        if type(model[key]) is not int or model[key] < 1:
            raise ValueError(f"Positive integer required for {key}")
    settings = model["settings"]
    if set(settings) - {"temperature", "reasoning_effort", "seed"}:
        raise ValueError("Unsupported model settings")
    if ("temperature" in settings and (type(settings["temperature"]) not in (float, int)
                                      or not 0 <= settings["temperature"] <= 2)
            or ("seed" in settings and type(settings["seed"]) is not int)
            or ("reasoning_effort" in settings and not isinstance(settings["reasoning_effort"], str))):
        raise ValueError("Invalid values for temperature, seed or reasoning effort")
    if type(config["dispatch_seed"]) is not int:
        raise ValueError("Set an integer dispatch seed")
    seeds = config["order_seeds"]
    if len(seeds) != 2 or any(type(seed) is not int for seed in seeds) or seeds[0] == seeds[1]:
        raise ValueError("Set two distinct integer order seeds")
    for key in ("output_tokens", "chunk_input_tokens", "input_headroom_tokens", "max_attempts"):
        if type(config[key]) is not int or config[key] < 1:
            raise ValueError(f"Positive integer required for {key}")
    for pricing in (model, config["external_reserves_usd"]):
        for key, amount in pricing.items():
            if pricing is model and key not in {"input_usd_per_million", "output_usd_per_million", "cached_input_usd_per_million"}:
                continue
            if type(amount) not in (float, int) or not 0 <= amount < float("inf"):
                raise ValueError(f"Finite nonnegative price required for {key}")
    if model.get("cached_input_usd_per_million", 0) > model["input_usd_per_million"]:
        raise ValueError("Cached input price cannot exceed the full input reserve rate")
    if set(config["external_reserves_usd"]) != {"audit", "judging"}:
        raise ValueError("Declare separate audit and judging reserves, including zero")
    if "external_estimates" in config:
        estimates = config["external_estimates"]
        if set(estimates) != {"audit", "judging"} or any(
            set(phase) != {"requests", "input_tokens", "output_tokens"}
            or any(type(value) is not int or value < 0 for value in phase.values())
            for phase in estimates.values()
        ):
            raise ValueError("External estimates need nonnegative requests, input and output tokens for each phase")


def build_plan(manifest, sources, config, prompt):
    require_corpus(manifest, sources)
    validate_config(config)
    corpus_hash = stable_hash(manifest)
    config_hash = stable_hash(config)
    prompt_hash = stable_hash(prompt)
    model = config["model"]
    encoder, tokenizer = reference_tokenizer()
    encoding = model.get("tokenizer", tokenizer["encoding"])
    if encoding != tokenizer["encoding"]:
        encoder = tiktoken.get_encoding(encoding)
        tokenizer = {**tokenizer, "encoding": encoding,
                     "vocabulary_hash": stable_hash([(key.hex(), rank) for key, rank in encoder._mergeable_ranks.items()])}
    blocks = {path: source_block(path, sources[path]) for path in sorted(sources)}
    paths = list(blocks)
    headroom = config["input_headroom_tokens"]

    def tokens(value):
        return len(encoder.encode_ordinary(value))

    prompt_tokens = tokens(prompt)

    def input_tokens(items):
        return prompt_tokens + tokens("".join(blocks[path] for path in items))

    chunks = []
    current = []
    for path in paths:
        if input_tokens([path]) + headroom > config["chunk_input_tokens"]:
            raise ValueError(f"{path} exceeds the configured whole-file chunk input limit")
        if current and input_tokens([*current, path]) + headroom > config["chunk_input_tokens"]:
            chunks.append(current)
            current = []
        current.append(path)
    chunks.append(current)
    if len(chunks) < 2:
        raise ValueError("The chunk limit produces fewer than two chunks")
    orders = {"A": [paths], "C": chunks, "A2": [paths]}
    for condition, seed in zip(("B1", "B2"), config["order_seeds"], strict=True):
        orders[condition] = [sorted(paths, key=lambda path: stable_hash([seed, path]))]
    if len({tuple(orders[key][0]) for key in ("A", "B1", "B2")}) != 3:
        raise ValueError("A, B1 and B2 need distinct orders. Choose different frozen seeds or a larger corpus")
    allocations = []
    for condition in CONDITIONS:
        groups = orders[condition]
        if sorted(path for group in groups for path in group) != paths:
            raise ValueError(f"{condition} does not cover the corpus exactly once")
        quotient, remainder = divmod(config["output_tokens"], len(groups))
        if quotient < 1:
            raise ValueError("The total output allowance cannot cover all chunks")
        allocations.extend((condition, index, group, quotient + int(index < remainder))
                           for index, group in enumerate(groups))

    jobs = {}
    requests = []
    for condition, index, group, output in allocations:
        code = "".join(blocks[path] for path in group)
        code_tokens = tokens(code)
        estimate = prompt_tokens + code_tokens
        input_bound = estimate + headroom
        if (input_bound > model["max_input_tokens"] or output > model["max_output_tokens"]
                or input_bound + output > model["context_window"]):
            raise ValueError(f"{condition}[{index}] exceeds the configured model limits")
        payload = {"model": model["id"], **model["settings"], "max_completion_tokens": output,
                   "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": code}]}
        payload_hash = stable_hash(payload)
        request_id = stable_hash([REVISION, corpus_hash, config_hash, prompt_hash, condition, index, payload_hash])
        jobs[request_id] = payload
        reserve = (input_bound * model["input_usd_per_million"]
                   + output * model["output_usd_per_million"]) / 1_000_000
        requests.append({"request_id": request_id, "condition": condition, "chunk": index, "files": group,
                         "payload_hash": payload_hash, "code_tokens": code_tokens, "input_tokens": estimate,
                         "input_bound": input_bound, "output_tokens": output, "reserve_usd": reserve})

    estimates = {}
    for condition in CONDITIONS:
        rows = [row for row in requests if row["condition"] == condition]
        estimates[condition] = {"requests": len(rows), "input_tokens": sum(row["input_tokens"] for row in rows),
                                "output_tokens": sum(row["output_tokens"] for row in rows),
                                "one_attempt_usd": sum(row["reserve_usd"] for row in rows)}
    for condition in ("B1", "B2", "A2"):
        estimates[condition]["input_token_delta_from_A"] = estimates[condition]["input_tokens"] - estimates["A"]["input_tokens"]
    requests.sort(key=lambda row: stable_hash([config["dispatch_seed"], row["request_id"]]))
    detector_reserve = math.fsum(row["reserve_usd"] for row in requests) * config["max_attempts"]
    external = config["external_reserves_usd"]
    phases = {"detector": {"requests": len(requests),
                           "input_tokens": sum(row["input_tokens"] for row in requests),
                           "output_tokens": sum(row["output_tokens"] for row in requests),
                           "all_attempts_usd": detector_reserve},
              **{phase: {**config.get("external_estimates", {}).get(phase, {
                            "requests": None, "input_tokens": None, "output_tokens": None}),
                         "reserve_usd": amount} for phase, amount in external.items()}}
    value = {"revision": REVISION, "corpus_hash": corpus_hash, "config_hash": config_hash,
             "prompt_hash": prompt_hash, "tokenizer": tokenizer, "config": config, "requests": requests,
             "estimates": estimates, "phases": phases, "comparison_reserve_usd": detector_reserve + sum(external.values())}
    return {**value, "plan_hash": stable_hash(value)}, jobs


def load_plan(plan, manifest, sources, prompt):
    regenerated, jobs = build_plan(manifest, sources, plan["config"], prompt)
    if stable_hash(plan) != stable_hash(regenerated):
        raise ValueError("Frozen request plan does not reproduce")
    return jobs


def validate_site(site, files):
    start, end = site["lines"]
    return site["file"] in files and 1 <= start <= end <= files[site["file"]]


def reference_coverage(plan, manifest, reference, *, fixture=False, include_candidates=False):
    corpus_hash = stable_hash(manifest)
    if reference["corpus_hash"] != corpus_hash or reference["kind"] != ("fixture" if fixture else "historical"):
        raise ValueError("Reference must be bound to this corpus and run mode")
    files = {item["path"]: item["lines"] for item in manifest["files"]}
    seen = set()
    coverage = []
    for bug in reference["bugs"]:
        bug_id = bug["id"]
        evidence = bug["evidence"]
        if (not bug_id or bug_id in seen or not bug["cause"].strip() or not bug["basis"].strip()
                or bug["status"] not in {"accepted", "candidate"}
                or type(bug["evidence_complete"]) is not bool
                or not validate_site(bug["site"], files)
                or not all(validate_site(site, files) for site in evidence)
                or (bug["evidence_complete"] and not evidence)):
            raise ValueError(f"Invalid or duplicate reference defect: {bug_id}")
        seen.add(bug_id)
        if bug["status"] != "accepted" and not include_candidates:
            continue
        required = {site["file"] for site in [bug["site"], *evidence]}
        positions = {}
        for row in plan["requests"]:
            positions.setdefault(row["condition"], {})
            positions[row["condition"]].update({path: {"chunk": row["chunk"], "file_index": index}
                                                for index, path in enumerate(row["files"]) if path in required})
        chunk_count = len({value["chunk"] for value in positions["C"].values()})
        group = ("unknown" if bug["evidence_complete"] is not True
                 else "co_located" if chunk_count == 1 else "split")
        coverage.append({"id": bug_id, "status": bug["status"], "group": group, "positions": positions})
    return coverage
