# Evidence relocation experiment

Implementation of [the proposed protocol](experiment-plan.md) with recorded deviations in [DEVIATIONS.md](DEVIATIONS.md). Three parallel workstreams share [artifact contracts](docs/agents/contracts.md); the reusable [orchestration plan](docs/agents/orchestration.md) defines ownership and acceptance gates. Start future agent work at [AGENTS.md](AGENTS.md).

The dataset templates, distractor bank, and witness scripts are released under the [MIT license](LICENSE), which also satisfies the open-source-codebase clause of the GitHub CodeQL terms under which the pinned analyzer runs.

## Local setup and offline smoke

Python 3.12; dependencies are pinned in `requirements.lock`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m unittest discover -s experiment/tests -v
.venv/bin/python -m experiment.src.pipeline --output-dir experiment/runs/offline-smoke
```

The first tokenizer use downloads the `cl100k_base` vocabulary to the standard tiktoken cache. Artifacts record its fingerprint. The pipeline produces three candidate tasks, 12 serialized contexts, pinned analyzer reproductions (Pylint E1121, and CodeQL `py/sql-injection` / `py/file-not-closed` through `configs/codeql.json`, which requires a local CodeQL CLI install — see [dataset notes](docs/agents/dataset.md)), 24 mock requests, mechanical adjudications, scored outcomes, analysis, report, and a reproduction manifest. Mock responses contain no findings and are not scientific measurements. Rerunning against the same output directory resumes requests; use a new directory after changing configuration or source inputs.

## Pilot stage

The pilot config builds 72 candidate tasks across six families, including a file leak that depends on ownership transfer from a separate module. Run `generate`, `serialize`, `witness`, and `reference` before source review. For this replication run source_review with the separate OpenAI reviewer config. Pass the hash-bound reviews to `validate --reviews` along with witness and analyzer artifacts. The OpenAI replication requires an approved automated verdict for every task in its live plan. See the [dataset notes](docs/agents/dataset.md) for review fields.

`experiment/configs/main.json` records a planned allocation. Main generation remains gated on additional independent lineages. JSON replaces the protocol's proposed YAML configuration format.

## Results

- **32K and 64K OpenAI study**. The [corrected paper](reports/openai-long-context.tex), [cell metrics and paired tests](reports/openai-long-context-results.json), and [target adjudications and corpus provenance](experiment/results/openai-long-context/) cover GPT-6 Sol and GPT-6 Luna at three evidence positions. The retrospective semantic rescore of PR #17 is provisional pending human review. The earlier 8K [OpenAI replication](reports/openai-replication-results.json) provides historical context.
- **GLM pilot half (Nov 2026)**: first live evaluation — glm-4.6 + glm-4.5-air over 60 accepted quartets, 480 requests, $2.40. Ordinary recall at ceiling for both models (glm-4.6 100% near and far; glm-4.5-air 97% near / 100% far); no detectable distance effect at 8k tokens; the strict-proxy hint on air (−7 pp, 2 discordant pairs, p=0.5) is underpowered. Artifacts and the full outcome report: [experiment/results/glm-pilot/](experiment/results/glm-pilot/report.md). Endpoint: `docs/agents/evaluation-brief.md` governs the OpenAI half and merged analysis.

## Long-context reproduction

Use the frozen configuration and wheel pins in the provenance artifact to replay the corpus. Run `long_context_corpus --pins <provenance.json>` to collect the source-only backgrounds and `long_context --make-cores` to rebuild the target pairs. Run the pinned reference analyzers and runtime witnesses, then `long_context` again to prepare the backgrounds. The paid `long_context_run` phases are `audit`, `pilot`, and `main`. `long_context_analysis --adjudications` recomputes metrics and tests from the original journals and explicit verdicts without new API calls. The [outcome notes](experiment/results/openai-long-context/README.md) give the rubric and replay command. The [dataset notes](docs/agents/dataset.md) describe corpus replay. The [inference notes](docs/agents/inference.md) describe the budget and restart procedure.

## Repository snapshot pilot

Use the [repository pilot runbook](experiment/repository-pilot/RUNBOOK.md) to rebuild the frozen Luigi corpus, compare file order and whole-file chunking, and replay adjudicated outcomes. The offline fixture requires no model credentials.

## Scientific gates

Candidate validation records rejection reasons instead of claiming dataset acceptance. Live inference requires accepted validation bound to the exact context hashes, reproduced pinned analyzer results, the configured independent or automated source-review policy, and verified model configuration. See [dataset notes](docs/agents/dataset.md) for analyzer/review artifact formats and [inference notes](docs/agents/inference.md) for live preflight and resume behavior. API keys stay in environment variables.

`models.json` contains mock placeholders. `models-openai.json` defines the separately verified live GPT-6 Sol and GPT-6 Luna configuration and a $100 cumulative ceiling. Start the calibration subset with repeated `run --task-id` arguments for one approved task per family, using the full rendered file, full validation file, and final output path. Rerun without the subset flags to continue the same plan after checking real usage and summing prior source-audit and access-check spend into prior_spend_usd. Keep the mock and live directories separate.

Use mechanical_review for this mechanical replication. Interpret ordinary recall as a location/category match and strict recall as a citation proxy. Human review is required for claims about correctness of explanations. Regenerate `score → analyze → report`; [evaluation notes](docs/agents/evaluation.md) describe commands and limitations. Unreviewed outcomes remain missing rather than incorrect. Main-study hierarchical modeling, power simulation, and preregistration remain gates before confirmatory inference.

The [GitHub CodeQL Terms](https://github.com/github/codeql-cli-binaries/blob/main/LICENSE.md) permit this academic use on the MIT-licensed corpus. Generate databases locally and do not redistribute the CLI. Use matching pinned CLI and query-pack versions with a machine-local `--codeql-config`. The [dataset notes](docs/agents/dataset.md) record verified layouts and analyzer limits.

Pinned Pylint reproduction for the call-argument candidate:

```sh
.venv/bin/python -m experiment.src.reference --tasks experiment/runs/offline-smoke/tasks.jsonl --output-dir experiment/runs/reference-pylint
.venv/bin/python -m experiment.src.validate --tasks experiment/runs/offline-smoke/tasks.jsonl --rendered experiment/runs/offline-smoke/rendered.jsonl --analyzers experiment/runs/reference-pylint/analyzers.jsonl --output experiment/runs/reference-pylint/validation.jsonl
```

Pylint 4.0.4 reproduces E1121 at `consumer.py:4` on the buggy source and no finding on the repair. This verifies one rule/template, and does not accept the task or verify other families. Invocation records, raw output, normalized JSON, exact reconstructed sources, and hashes are retained. The runner uses fresh source directories so stale files cannot change import resolution.
