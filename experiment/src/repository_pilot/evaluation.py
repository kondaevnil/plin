from collections import Counter
from urllib.parse import quote

from ..common import stable_hash
from .execution import accounting
from .planning import CONDITIONS

VERDICTS = {"confirmed", "refuted", "insufficient"}
GROUPS = ("co_located", "split", "unknown")
PAIRS = (("A", "C"), ("A", "B1"), ("A", "B2"), ("A", "A2"))


def findings(manifest, histories):
    corpus_hash = stable_hash(manifest)
    snapshot = manifest["snapshot"]
    base = snapshot["browse_url"].rstrip("/")
    by_id = {}
    for request_id, history in histories.items():
        if not history or history[-1]["status"] not in {"ok", "partial"}:
            continue
        attempt = history[-1]
        response_hash = attempt["response_hash"]
        for index, finding in attempt["findings"]:
            finding_id = stable_hash([corpus_hash, request_id, response_hash, index])
            links = []
            for site in [finding, *finding["evidence"]]:
                start, end = site["lines"]
                link = f'{base}/blob/{snapshot["commit"]}/{quote(site["file"])}#L{start}-L{end}'
                links.append({"file": site["file"], "lines": site["lines"], "url": link})
            by_id[finding_id] = {"finding_id": finding_id, "corpus_hash": corpus_hash,
                                 "response_hash": response_hash, "claim": finding, "citations": links,
                                 "request_id": request_id}
    return by_id


def review_packet(manifest, sources, claims):
    return {"corpus_hash": stable_hash(manifest), "snapshot": manifest["snapshot"]["commit"],
            "sources": sources,
            "claims": [{key: value for key, value in claims[finding_id].items() if key != "request_id"}
                       for finding_id in sorted(claims)]}


def index_review(rows, claims, mode, detector_model):
    indexed = {}
    for row in rows:
        finding_id = row["finding_id"]
        if finding_id not in claims or finding_id in indexed:
            raise ValueError("Unexpected or duplicate review finding ID")
        if any(row[key] != claims[finding_id][key] for key in ("corpus_hash", "response_hash")):
            raise ValueError(f"Review refers to different source or response: {finding_id}")
        provenance = row["provenance"]
        kinds = {"fixture"} if mode == "fixture" else {"human", "model"}
        if provenance["kind"] not in kinds or not provenance["reviewer"].strip() or not row["rationale"].strip():
            raise ValueError(f"Missing review rationale or provenance: {finding_id}")
        if provenance["kind"] == "model" and (provenance["reviewer"] == detector_model
                or not provenance.get("artifact_id", "").strip()):
            raise ValueError("Model verdicts need a separate model and a saved review artifact identifier")
        indexed[finding_id] = row
    return indexed


def validate_reviews(validity, matching, claims, reference, mode, detector_model=None):
    verdicts = index_review(validity, claims, mode, detector_model)
    matches = index_review(matching, claims, mode, detector_model)
    targets = {bug["id"] for bug in reference["bugs"] if bug["status"] == "accepted"}
    if set(matches) - set(verdicts) or any(row["status"] not in VERDICTS for row in verdicts.values()):
        raise ValueError("Match only findings with a valid existence verdict")
    root_decisions = {}
    target_roots = {}
    for finding_id, match in matches.items():
        verdict = verdicts[finding_id]
        status = verdict["status"]
        root = match["root_id"]
        target = match["reference_id"]
        possible = match["possible_reference_ids"]
        if (not isinstance(root, str) or not root.strip() or (target is not None and target not in targets)
                or (status != "confirmed" and target is not None)
                or (possible is None and status != "insufficient")
                or (possible is not None and (not isinstance(possible, list) or not set(possible) <= targets
                                              or len(set(possible)) != len(possible)))
                or (possible and status != "insufficient")
                or match["validity_hash"] != stable_hash(verdict)
                or match["reference_hash"] != stable_hash(reference)):
            raise ValueError(f"Invalid or stale semantic match: {finding_id}")
        decision = status, target, None if possible is None else tuple(sorted(possible))
        if root in root_decisions and root_decisions[root] != decision:
            raise ValueError(f"Conflicting verdicts for shared root {root}")
        root_decisions[root] = decision
        if target is not None and target_roots.setdefault(target, root) != root:
            raise ValueError(f"Reference {target} maps to more than one semantic root")
    return verdicts, matches


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def condition_results(plan, histories, claims, verdicts, matches, coverage):
    targets = {row["id"] for row in coverage}
    model = plan["config"]["model"]["id"]
    results = {}
    for condition in CONDITIONS:
        request_ids = [row["request_id"] for row in plan["requests"] if row["condition"] == condition]
        attempts = [row for key in request_ids for row in histories[key]]
        states = Counter(histories[key][-1]["status"] if histories[key] else "not_attempted" for key in request_ids)
        complete = states["ok"] + states["empty"] == len(request_ids)
        condition_claims = [finding_id for finding_id, claim in claims.items() if claim["request_id"] in request_ids]
        roots = {}
        ungrouped = 0
        possible_targets = set() if complete else targets.copy()
        detected = set()
        for finding_id in condition_claims:
            match = matches.get(finding_id)
            verdict = verdicts.get(finding_id)
            if match is None:
                ungrouped += 1
                if verdict is None or verdict["status"] != "refuted":
                    possible_targets.update(targets)
                continue
            status = verdict["status"]
            roots[match["root_id"]] = status
            if match["reference_id"] is not None:
                detected.add(match["reference_id"])
            if status == "insufficient":
                possible_targets.update(targets if match["possible_reference_ids"] is None
                                        else match["possible_reference_ids"])
        unknown = possible_targets - detected
        missed = targets - detected - unknown
        count = Counter(roots.values())
        confirmed, refuted, insufficient = (count[status] for status in ("confirmed", "refuted", "insufficient"))
        resolved = confirmed + refuted
        total = resolved + insufficient
        usage = [item["usage"] for item in attempts if isinstance(item.get("usage"), dict)
                 and all(type(item["usage"].get(field)) is int and item["usage"][field] >= 0
                         for field in ("prompt_tokens", "completion_tokens"))]
        reported_models = sorted({item["resolved_model_id"] for item in attempts if item.get("resolved_model_id")})
        results[condition] = {
            "complete": complete, "requests": len(request_ids), "attempts": len(attempts),
            "failures": sum(item["status"] not in {"ok", "empty", "partial"} for item in attempts),
            "rejected_findings": sum(len(item.get("rejected_findings", ())) for item in attempts),
            "request_states": dict(states), "declared_model": model, "returned_models": reported_models,
            "prompt_tokens": sum(item["prompt_tokens"] for item in usage) if usage else None,
            "completion_tokens": sum(item["completion_tokens"] for item in usage) if usage else None,
            "attempts_without_usage": len(attempts) - len(usage),
            "attempt_costs_known_usd": sum(item["cost_usd"] for item in attempts if item["cost_usd"] is not None),
            "attempts_without_cost": sum(item["cost_usd"] is None for item in attempts),
            "findings": len(condition_claims), "ungrouped_findings": ungrouped,
            "precision": {"confirmed": confirmed, "refuted": refuted, "insufficient": insufficient,
                          "resolved_denominator": resolved, "estimate": ratio(confirmed, resolved),
                          "bounds": [ratio(confirmed, total), ratio(confirmed + insufficient, total)],
                          "provisional": bool(ungrouped or not complete)},
            "recall": {"denominator": len(targets), "detected": sorted(detected), "missed": sorted(missed),
                       "unknown": sorted(unknown), "estimate": ratio(len(detected), len(targets)) if not unknown else None,
                       "bounds": [ratio(len(detected), len(targets)), ratio(len(detected | unknown), len(targets))]},
        }
    return results


def paired(left, right, targets):
    if not targets:
        return {"available": False, "reason": "No accepted reference defects in this group"}
    first, second = (set(row["recall"]["detected"]) for row in (left, right))
    unknown = (set(left["recall"]["unknown"]) | set(right["recall"]["unknown"])) & targets
    known = targets - unknown
    return {"available": bool(known), "both": sorted(known & first & second),
            "left_only": sorted(known & (first - second)), "right_only": sorted(known & (second - first)),
            "neither": sorted(known - first - second), "unknown": sorted(unknown),
            **({"reason": "Every reference outcome is unknown for at least one condition"} if not known else {})}


def analyze(root, plan, manifest, histories, claims, validity, matching, coverage, reference, mode):
    verdicts, matches = validate_reviews(validity, matching, claims, reference, mode, plan["config"]["model"]["id"])
    conditions = condition_results(plan, histories, claims, verdicts, matches, coverage)
    targets = {row["id"] for row in coverage}
    comparisons = {f"{left}/{right}": paired(conditions[left], conditions[right], targets) for left, right in PAIRS}
    comparisons["A/C"]["by_evidence_group"] = {
        group: paired(conditions["A"], conditions["C"], {row["id"] for row in coverage if row["group"] == group})
        for group in GROUPS}
    return {"mode": mode, "snapshot": manifest["snapshot"], "plan_hash": plan["plan_hash"],
            "corpus_hash": stable_hash(manifest), "reference_hash": stable_hash(reference),
            "review_hashes": {"validity": stable_hash(verdicts), "matching": stable_hash(matches)},
            "review_provenance": {stage: dict(Counter(row["provenance"]["kind"] for row in rows.values()))
                                  for stage, rows in (("validity", verdicts), ("matching", matches))},
            "evidence_counts": {group: sum(row["group"] == group for row in coverage) for group in GROUPS},
            "coverage": coverage, "estimates": plan["estimates"], "phase_estimates": plan["phases"],
            "complete_passes": [key for key in CONDITIONS if conditions[key]["complete"]],
            "incomplete_passes": [key for key in CONDITIONS if not conditions[key]["complete"]],
            "conditions": conditions, "comparisons": comparisons,
            "accounting": accounting(root, plan, histories, mode)}


def report_markdown(report):
    def number(value):
        return "Unavailable" if value is None else f"{value:.3f}"

    def ids(values):
        return ", ".join(values) or "—"

    lines = ["# Repository snapshot pilot", "", f'Mode **{report["mode"]}**',
             f'Snapshot `{report["snapshot"]["commit"]}`', f'Plan `{report["plan_hash"]}`', ""]
    if report["mode"] == "fixture":
        lines.extend(["Fixture outcomes exercise the workflow. They provide no measure of detector performance.", ""])
    if any(stage.get("model") for stage in report["review_provenance"].values()):
        lines.extend(["Results that use model verdicts remain provisional pending human adjudication.", ""])
    lines.extend([f'Complete passes **{ids(report["complete_passes"])}**',
                  f'Incomplete passes **{ids(report["incomplete_passes"])}**', "",
                  "| Pass | Failed attempts | Final request states | Rejected findings | Input / output tokens | Observed attempt cost | Recall [bounds] | Precision [bounds] | Insufficient roots / ungrouped claims |",
                  "| --- | ---: | --- | ---: | --- | ---: | --- | --- | --- |"])
    for condition, result in report["conditions"].items():
        precision = result["precision"]
        recall = result["recall"]
        states = ", ".join(f'{key}={value}' for key, value in sorted(result["request_states"].items()) if value)
        recall_display = number(recall["estimate"]) + " [" + ", ".join(map(number, recall["bounds"])) + "]"
        precision_display = number(precision["estimate"]) + " [" + ", ".join(map(number, precision["bounds"])) + "]"
        if precision["provisional"]:
            precision_display += " (partial)"
        input_tokens = result["prompt_tokens"] if result["prompt_tokens"] is not None else "—"
        output_tokens = result["completion_tokens"] if result["completion_tokens"] is not None else "—"
        lines.append(f'| {condition} | {result["failures"]} | {states} | {result["rejected_findings"]} | '
                     f'{input_tokens} / {output_tokens} | '
                     f'${result["attempt_costs_known_usd"]:.6f} | {recall_display} | {precision_display} | '
                     f'{precision["insufficient"]} / {result["ungrouped_findings"]} |')
    lines.extend(["", "Recall uses the frozen set. Precision uses unique semantically grouped claims with a definite verdict. "
                  "Its bounds include grouped insufficient verdicts. A partial response contributes its valid findings. "
                  "Rejected entries count separately and unresolved reference outcomes remain unknown.", "",
                  "## Paired reference outcomes", "",
                  "| Comparison | Both | Left only | Right only | Neither | Unknown |",
                  "| --- | --- | --- | --- | --- | --- |"])
    for label, result in report["comparisons"].items():
        rows = [(label, result)]
        rows.extend((f"{label} · {group} (n={report['evidence_counts'][group]})", subgroup)
                    for group, subgroup in result.get("by_evidence_group", {}).items())
        for name, pair in rows:
            if "both" not in pair:
                lines.append(f'| {name} | {pair["reason"]} | — | — | — | — |')
                continue
            lines.append(f'| {name} | ' + " | ".join(ids(pair[key]) for key in
                         ("both", "left_only", "right_only", "neither", "unknown")) + " |")
    totals = report["accounting"]
    lines.extend(["", f'Known spend **${totals["known_usd"]:.6f}**. '
                  f'Held or unreconciled **${totals["held_usd"]:.6f}**.',
                  "Per-pass costs use available provider usage at frozen prices. The overall total includes reconciled spend.",
                  "", "A/A2 is one repeat at a fixed order. Interpret all contrasts within this snapshot.", ""])
    return "\n".join(lines)
