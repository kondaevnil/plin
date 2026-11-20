# Add and run an external task

Start with one public Python defect whose explanation needs two files. Pick pinned buggy and fixed revisions and check the license at those revisions. Keep upstream IDs and fetch instructions in Git if you cannot redistribute the source. Work with complete Python files and use an unchanged call site in file A and a repaired definition in file B. Include enough varied, unchanged source files for the serializer to make both layouts.

Make a JSON manifest using the metadata and annotation fields from `experiment/templates/smoke.json`. Replace its inline `sources` with a `files` array of source-relative paths present in both checkouts. Set unique task and template IDs, the split and category, and the A/B block IDs (file paths). In `annotation.provenance` provide `dataset`, `revision`, `original_id`, `source_url`, and `license`. Record the exact buggy and fixed upstream revisions there as well.

From the repo root, activate the environment described in the README. Then run:

```sh
r=experiment/runs/external-smoke
python -m experiment.src.import_external --manifest manifest.json \
  --buggy-dir /path/to/buggy --clean-dir /path/to/fixed --output "$r/tasks.jsonl"
python -m experiment.src.serialize --tasks "$r/tasks.jsonl" --output "$r/rendered.jsonl"
python -m experiment.src.reference --tasks "$r/tasks.jsonl" --output-dir "$r/reference"
python -m experiment.src.validate --tasks "$r/tasks.jsonl" --rendered "$r/rendered.jsonl" \
  --analyzers "$r/reference/analyzers.jsonl" --reviews "$r/reviews.jsonl" --output "$r/validation.jsonl"
```

The reference command supports Pylint E1121. For other supported analyzers, supply the source-bound manifest described in [dataset notes](agents/dataset.md). An independent reviewer supplies the review record. Read every validation reason before proceeding. Near and far should have different block orders and identical source hashes within each label.

For an offline rehearsal, use `--mode mock` with `experiment/configs/models.json`. For live inference, prepare a separate verified model config with official price references, exact model IDs, and a ceiling below $10 covering every planned attempt. Use the configured environment variable for credentials. Run the whole quartet through one request journal so its retry estimates count against one ceiling.

```sh
python -m experiment.src.run --mode live --models /path/to/verified-models.json \
  --prompt experiment/prompts/review_v1.txt --rendered "$r/rendered.jsonl" \
  --validation "$r/validation.jsonl" --output "$r/requests.jsonl"
touch "$r/adjudications.jsonl"
python -m experiment.src.score --requests "$r/requests.jsonl" \
  --expected "$r/requests.jsonl.expected.jsonl" --adjudications "$r/adjudications.jsonl" \
  --output "$r/scored.jsonl" --review-queue "$r/review_queue.jsonl"
python -m experiment.src.analyze --scored "$r/scored.jsonl" --output "$r/analysis.json"
python -m experiment.src.report --analysis "$r/analysis.json" --output "$r/report.md"
```

Give the review queue and separately controlled source evidence to reviewers. Rerun scoring and reporting when their adjudications are ready. The [statistics notebook](../experiment/notebooks/smoke_statistics.ipynb) uses the same scoring and analysis functions and shows transport and parse errors alongside paired detection metrics.
