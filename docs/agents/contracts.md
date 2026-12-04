# Shared artifact contracts (v1)

All artifacts are UTF-8 JSON/JSONL, with deterministic sorted-key hashing via `experiment.src.common`. Paths in model output refer to original source. JSON configs intentionally use `.json` instead of YAML to keep the runtime small. Each CLI accepts explicit input/output paths; no import-time work or network.

`tasks.jsonl`, one base task per row:
- `task_id`, `template_id`, `source_group`, `family`, `category`, `split`.
- `sources`: `{buggy: {path: text}, clean: {path: text}}`; private complete executable source trees.
- `blocks`: `{buggy: [{block_id, file, symbol, start_line, text}], clean: [...]}`. Full files or complete AST nodes only; retain the same block IDs across labels.
- `a_block_id`, `b_block_id`; `annotation` carries `defect_site`, `evidence_site`, `required_explanation`, `rule_id`, `reference_analyzer`, `review_status` and provenance. Never serialize annotation to a model.

`rendered.jsonl`, one variant per row:
- `task_id`, `variant_id` (`<task_id>:<near|far>:<buggy|clean>`), `condition` (`near|far`), `label` (`buggy|clean`), `template_id`, `family`, `category`.
- `context` (model-facing code blocks only), `context_hash`, `source_hash`, `block_order`, `positions`, `tokenizer`, `code_context_tokens`.
- `positions`: `a_start`, `a_end`, `b_start`, `b_end`, `normalized_distance`, `boundary_gap`; starts/ends in reference tokens. Tokenizer identity/revision must be recorded, no character-count stand-in for tokens.

`validation.jsonl`, one task per row: `task_id`, `accepted` boolean, `checks` object, `reasons` list; retains analyzer availability/reproduction and independent-review status. Production inference requires a supplied validation file and all submitted task IDs accepted. Candidate artifacts may be rendered/tested before acceptance.

For the independently reviewed pilot, each accepted record includes `checks.independent_review` and `review_record_hash`, plus `source_hashes` for both exact trees and `rendered_hashes` for the four variants. A separate approval record contains `task_id`, `reviewer`, `author`, `decision`, `source_hashes`, `evidence_necessary`, `clean_scoped_review` and `justification`. Approval is scoped to those exact trees. The automated alternative also binds the exact two source hashes. It records `reviewer_type=automated`, the configured separate model, provider request ID, four scope decisions, and a rationale. The resulting validation row retains the review-policy identity.

`requests.jsonl`, one completed attempt record per row:
- `request_id` stable across transport retries, `attempt`, `task_id`, `variant_id`, `condition`, `label`, `template_id`, `family`, `category`, `model_id`, `repetition`.
- `payload_hash`, `context_hash`, `prompt_hash`, `dataset_hash`, `settings`, `timestamp`, `latency_seconds`, `usage`, `raw_response`, `finish_reason`, `provider_request_id`, `transport_status`, `parse_status`, `cost_estimate`, `mode` (`mock|live`). Preserve failed attempts and resume from completed logical requests only. Never retry malformed/incorrect responses.
- Runner may add fields. Parsed response JSON must satisfy the frozen prompt schema. `raw_response` stays a string; `transport_status` is `ok|error`; `parse_status` is `ok|invalid|not_attempted`.

`adjudications.jsonl`, one completed logical request per row:
- `request_id`, `reviewer`, `target_detected` (ordinary finding), `strict_detected`, `target_false_positive`, `evidence_cited`, `valid_unrelated_findings`, `false_findings`, `notes`.
- Booleans/null: null means pending. Strict requires ordinary finding plus correct violation and connection of cross-fragment facts; citation is separate. `valid_unrelated_findings` and `false_findings` are counts or null. No implicit semantic grading from text matching. Multiple reviewers allowed; disagreements require explicit adjudication.
- Optional `adjudicator: true` resolves conflicts. `exclude_quartet: true` requires `exclusion_reason` and excludes every response with the same dataset hash/task ID from scientific metrics; operational costs/errors remain reported.

Scored/analysis artifacts join through IDs, not array order. Keep missing/invalid responses explicit; primary analysis uses complete matched pairs. Mock and live rows must never pool into research results. Preserve template/task clustering and quartet/model grouping for uncertainty. Reports label unsupported/unimplemented confirmatory methods and pending review plainly.

Common functions owned by orchestrator: `read_jsonl(path)`, `write_jsonl(path, rows)`, `stable_hash(value)`, `read_json(path)`, `write_json(path, value)`; all use pathlib-compatible paths. No agent creates another JSONL/hash helper.

## Repository snapshot pilot

The separate `experiment.src.repository_pilot` entry point uses a Git-blob corpus manifest, a config- and prompt-bound whole-file request plan, per-attempt intent and outcome journals, and two review imports bound to exact response and corpus hashes. A mixed-validity response has status `partial`. Replay validates entries independently, preserves original array indices, and records rejected entries by index and reason. Existence review sees only source and eligible claims. Matching uses source-reviewed root IDs and the frozen accepted reference. Fixture and live ledgers use separate run directories. See the [runbook](../../experiment/repository-pilot/RUNBOOK.md) for the schemas and replay.
