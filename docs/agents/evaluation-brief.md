# Task brief: evaluate the pilot end to end

Hand this to a future agent together with `AGENTS.md`, `docs/agents/contracts.md`, `docs/agents/inference.md`, `docs/agents/evaluation.md`, and `DEVIATIONS.md`. The agent owns nothing outside `experiment/runs/<live-run>/`, `experiment/configs/models.json`, and the report artifacts unless a contract change is approved first.

## Objective

Take the accepted pilot dataset through live inference, mechanical scoring, analysis, and report, producing one honest outcome report per model with paired near/far endpoints. No scientific shortcuts: mock and live outputs must never pool, and every gate in `DEVIATIONS.md` must be reflected in the report language.

## Starting state (verify, do not assume)

1. `experiment/runs/pilot-v1/` contains the offline pilot: `tasks.jsonl` (60 tasks), `rendered.jsonl` (240 contexts), `validation.jsonl`, `reference/analyzers.jsonl`, mock `requests.jsonl`, `adjudications.jsonl`, `scored.jsonl`, `analysis.json`, `report.md`, `manifest.json`. Confirm with `manifest.json` (`research_status: pilot_offline`) and count accepted tasks:
   `python -c "import json; rows=[json.loads(l) for l in open('experiment/runs/pilot-v1/validation.jsonl', encoding='utf-8')]; print(sum(r['accepted'] for r in rows), '/', len(rows))"`
2. If fewer than 60 are accepted, stop and diagnose first (read `reasons` per task; rerun `python -m experiment.src.pipeline --output-dir experiment/runs/pilot-v1 --config experiment/configs/pilot.json` only after a code/config fix, never to make a number look better).
3. `experiment/configs/models.json` still holds the two invalid mock models. They must be replaced before any live call.

## Step 1 — verify models and freeze the budget

- Pick two model families (exact product IDs, e.g. one OpenAI and one Google/Anthropic model). Record for each: exact `model_id` sent to the API, HTTPS endpoint, context window (contexts are ~8k reference tokens; confirm the native tokenizer fit plus 2,048 output), `input_usd_per_million`, `output_usd_per_million`, `tokenizer {encoding, revision}` matching installed tiktoken, `settings` (exactly one of `max_tokens`/`max_completion_tokens` plus supported decoding fields; omit unsupported ones — omission records provider defaults).
- Set `"verified": true`, `"verified_at": "<date>"` only after a human has checked access, pricing, and terms. API keys go in environment variables named by `api_key_env`; never in files.
- Raise `max_cost_usd` to a real ceiling. Worst-case preflight: the runner reserves `native_input + 256 framing + output cap` per attempt for all attempts of all requests (480 requests at repetitions=1; expect roughly 480 x ~10k input + 480 x 2k output tokens — compute the actual ceiling from the runner's own preflight message and have the human approve it).
- Decide the fenced-JSON policy BEFORE the first call: `run.parse_response` accepts only bare JSON; models frequently wrap in ```json fences. If you enable fence stripping, change `parse_response` with a test, record it in `DEVIATIONS.md`, and note that it changes the run hash (new output directory). Otherwise invalid outputs are counted, never retried.

## Step 2 — run live inference

```sh
$env:EXPERIMENT_API_KEY="<key>"  # or the per-model env vars configured in models.json
python -m experiment.src.run --mode live --rendered experiment/runs/pilot-v1/rendered.jsonl --validation experiment/runs/pilot-v1/validation.jsonl --models experiment/configs/models.json --prompt experiment/prompts/review_v1.txt --output experiment/runs/pilot-live/requests.jsonl
```

- Live mode refuses to start unless every rendered context hash is bound to an accepted validation row and each model is verified — do not weaken these checks.
- Changing models.json, the prompt, the dataset, or mode changes the run hash; a live run therefore needs its own output path (`pilot-live/`). Never overwrite the mock run's artifacts.
- The runner journals an intent before every attempt, fsyncs outcomes, retries only transport failures (429/5xx/timeouts) with unchanged payloads, and blocks resumption while any intent is unresolved (a crash mid-request requires reconciling provider billing before restarting; never delete intents).
- Monitor once mid-run: transport failure rate, `finish_reason` distribution (`length` means the 2,048 cap truncated JSON — that is data, do not retune mid-run), latency, and spend vs the ceiling. Abort above the ceiling; resume is safe.

## Step 3 — mechanical scoring and analysis

```sh
python -m experiment.src.mechanical_review --requests experiment/runs/pilot-live/requests.jsonl --tasks experiment/runs/pilot-v1/tasks.jsonl --output experiment/runs/pilot-live/adjudications.jsonl
python -m experiment.src.score --requests experiment/runs/pilot-live/requests.jsonl --adjudications experiment/runs/pilot-live/adjudications.jsonl --expected experiment/runs/pilot-live/requests.jsonl.expected.jsonl --output experiment/runs/pilot-live/scored.jsonl --review-queue experiment/runs/pilot-live/review_queue.jsonl
python -m experiment.src.analyze --scored experiment/runs/pilot-live/scored.jsonl --output experiment/runs/pilot-live/analysis.json
python -m experiment.src.report --analysis experiment/runs/pilot-live/analysis.json --tasks experiment/runs/pilot-v1/tasks.jsonl --rendered experiment/runs/pilot-v1/rendered.jsonl --validation experiment/runs/pilot-v1/validation.jsonl --output experiment/runs/pilot-live/report.md
```

- `mechanical_review` adjudicates parse-ok rows only; invalid and missing responses stay pending and are excluded from usable outcomes but reported as invalid-output/missing counts. Never synthesize adjudications for them.
- The analysis groups by model and refuses mixed dataset hashes; run one dataset per analysis. Report both endpoints per model: ordinary target recall (primary, mechanical location+category match, ±3-line window) and the strict proxy (detection plus citation of the other fragment), plus clean false-alarm rate, paired near/far tables with exploratory exact McNemar, hierarchical-bootstrap intervals, and missing-outcome bounds.

## Step 4 — the report must state

1. Dataset: 60 tasks, 5 families (no resource_management family — DEVIATIONS.md item 1), one template lineage per family (item 4), so cross-family claims cluster on five lineages.
2. Endpoints are mechanical (item 3): ordinary recall is not the protocol's human-adjudicated strict endpoint; the strict field is a citation proxy.
3. Analyzer recall is high by construction (tasks were selected by pinned-analyzer switch); reference-analyzer numbers are a coverage statement, not an unbiased tool ranking.
4. Power: ~60 paired tasks detect ~20-point recall differences at ~80% power under 30% discordance; smaller effects are inconclusive, not absent.
5. All transport failures, invalid outputs, truncations, costs (reserved vs actual), and any manually approved ceiling overruns.
6. Exploratory label on everything; no universal "distance effect" claim beyond this relocation, these lengths, these layouts, these five families, these models.

## Acceptance checklist

- [ ] All 60 tasks accepted before the first live call (or rejections diagnosed and recorded).
- [ ] models.json verified entries with real prices; keys only in environment variables.
- [ ] Live output in its own directory with expected-manifest, intent journal, and attempts preserved together.
- [ ] `mechanical_review` → `score` → `analyze` → `report` regenerate from artifacts; report hash-matches `analysis.json` and names both mock (if shown) and live runs separately.
- [ ] Report states all five DEVIATIONS.md consequences and the exploratory status.
- [ ] Changed files committed; `python -m unittest discover -s experiment/tests` green; notes (`docs/agents/evaluation.md`, `DEVIATIONS.md`) updated in the same change.

## Quality rules

Reuse before writing; no speculative layers; comments only for non-obvious intent; narrow diffs; boundary validation without silent exceptions; never swallow failures; never retry incorrect answers; never edit raw responses; when a number would improve by rerunning, that is not a reason to rerun.
