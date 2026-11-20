# Research loop runbook

Use the [source review packet](review-packet.md) to build the three task quartets and collect the independent reviews. Run validation with `--reviews "$run/reviews.jsonl"` after reviews arrive. The runner requires accepted records tied to the rendered context hashes.

The two candidate API IDs returned HTTP 200 from model metadata on 2026-11-20. The GPT-5.5 dated snapshot returned 404 with this account. GPT-6 Luna's vendor page lists the undated ID. The live config deliberately leaves verification false. Provide usable immutable IDs with verified prices and request settings, or approve the documented alias-based smoke deviation. [GPT-5.5](https://developers.openai.com/api/docs/models/gpt-5.5) · [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)

The planned variance pilot is 3 tasks × 4 variants × 2 models × 5 repeats = 120 calls. The provisional smoke is 24 new calls on the same cases. Their configured ceilings must total less than $10, including retries. Pilot configuration reserves up to $7.25 with no retries. A separate smoke config can reserve at most $2.74 if the pilot proceeds on that allocation. Use new output files for each phase. The estimated reserve uses measured o200k_base counts, 256 framing tokens and the full completion cap. Exact provider billing remains observable only from the provider. Record usage-based cost and any unavailable attempt costs.

After the accepted contexts and model configurations are ready, use the existing run command and generate the blinded sheet:

```sh
python -m experiment.src.run --mode live --models experiment/configs/research-models.json \
  --prompt experiment/prompts/review_v1.txt --rendered "$run/rendered.jsonl" \
  --validation "$run/validation.jsonl" --output "$run/pilot-requests.jsonl"
touch "$run/pilot-adjudications.jsonl"
python -m experiment.src.score --requests "$run/pilot-requests.jsonl" \
  --expected "$run/pilot-requests.jsonl.expected.jsonl" --adjudications "$run/pilot-adjudications.jsonl" \
  --output "$run/pilot-scored.jsonl" --review-csv "$run/blind-labels.csv"
python -m experiment.src.research_analysis --scored "$run/pilot-scored.jsonl" \
  --variance-only --forecast-reserve 6.3592 --output "$run/pilot-variance.json"
```

Share the sheet privately with two reviewers and give them the source evidence in canonical order by opaque request ID. Keep the model, distance, variant names, and expected outcomes out of the sheet. Reviewers may infer buggy/clean from the code. Mark the fields defined in [artifact contracts](../agents/contracts.md), using blank for unknown, then submit them as JSONL with real booleans and counts. Use a separate adjudicator row for conflicts. Rerun scoring with these rows. Do not copy mock data into the live sheet.

Use the same scoring command with a separate run prefix for the exploratory smoke. Omit `--variance-only` and pass that run's printed reserve to get task/model rates, task contrasts, intervals, missing-outcome bounds, cost summaries and parse diagnostics. The full experiment requires a powered set with independent case lineages.
