# Independent source review for the structural smoke set

Build the three tasks with Python 3.12.3 from the repository root.

```sh
run=experiment/runs/research-smoke
python -m experiment.external.build_scrapy19 --include-controls --output-dir "$run"
python -m experiment.src.reference --tasks "$run/tasks.jsonl" --output-dir "$run/reference"
python -m experiment.src.validate --tasks "$run/tasks.jsonl" --rendered "$run/rendered.jsonl" \
  --analyzers "$run/reference/analyzers.jsonl" --output "$run/validation.jsonl"
```

| Task | Buggy finding from Pylint 4.0.4 | Clean finding |
| --- | --- | --- |
| scrapy19 | E1101, caller.py:17 | No finding |
| call_001 | E1121, consumer.py:4 | No finding |
| format_001 | E1120, display.py:5 | No finding |

Read the selected source files, diffs, analyzer artifacts, and contexts. The exact input hashes and origins are in the generated records. For Scrapy, the caller is extracted from the Python standard library and explicitly constructs the Scrapy adapter. The adapter class comes from each original revision with a local URL parser stand-in. Some unrelated methods retain unresolved dependencies because the adapter is an extraction. Distractors are AST-normalized standard-library functions with source origins recorded in each task. Inspect them for misleading findings, residual dependencies, and answer hints before accepting. Regression tests and target annotations must stay separate from model requests. The three cases cover structural defects only, with two authored controls.

An independent non-author reviewer must verify that the intended defect requires A and B, the clean repair removes the target, and unrelated defects do not invalidate the task. For each approved task submit one JSONL row with `task_id`, reviewer and author names, the exact `source_hashes` object from validation, `decision: "approved"`, `evidence_necessary: true`, `clean_scoped_review: true`, and a specific `justification` string. Report rejection or ambiguity in the review issue. This packet records analyzer results without attesting to independent review.
