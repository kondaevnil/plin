# Evidence relocation experiment

Implementation of [the proposed protocol](experiment-plan.md). Three parallel workstreams share [artifact contracts](docs/agents/contracts.md); the reusable [orchestration plan](docs/agents/orchestration.md) defines ownership and acceptance gates. Start future agent work at [AGENTS.md](AGENTS.md).

## Local setup and offline smoke

Python 3.12; dependencies are pinned in `requirements.lock`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m unittest discover -s experiment/tests -v
.venv/bin/python -m experiment.src.pipeline --output-dir experiment/runs/offline-smoke
```

The first tokenizer use downloads the `cl100k_base` vocabulary to the standard tiktoken cache. Artifacts record its fingerprint. The pipeline produces three candidate tasks, 12 serialized contexts, pinned analyzer reproductions (Pylint E1121, and CodeQL `py/sql-injection` / `py/file-not-closed` through `configs/codeql.json`, which requires a local CodeQL CLI install — see [dataset notes](docs/agents/dataset.md)), 24 mock requests, a blinded review queue, scored pending outcomes, analysis, report, and a reproduction manifest. Mock responses contain no findings and are not scientific measurements. Rerunning against the same output directory resumes requests; use a new directory after changing configuration or source inputs.

`experiment/configs/pilot.json` and `main.json` record planned allocations; generation rejects these stages until independently designed, analyzer-verified templates exist. JSON replaces the protocol's proposed YAML configuration format to avoid a configuration dependency.

## Scientific gates

Candidate validation records rejection reasons instead of claiming dataset acceptance. Live inference requires accepted validation bound to the exact context hashes, reproduced pinned analyzer results, independent source review, and verified model configuration. See [dataset notes](docs/agents/dataset.md) for analyzer/review artifact formats and [inference notes](docs/agents/inference.md) for live preflight and resume behavior. API keys stay in environment variables.

`models.json` intentionally contains two unverified mock models, invalid placeholder endpoints, and no prices. Replace them with verified exact model IDs/settings/prices before a live run. No live model calls are part of setup or the offline pipeline.

Human reviewers determine ordinary finding detection, strict cross-fragment reasoning, citations, target false alarms, and unrelated findings. Fill the blinded queue, preserve reviewer identity, and resolve disagreements explicitly. Regenerate `score → analyze → report`; [evaluation notes](docs/agents/evaluation.md) describe commands and limitations. Unreviewed outcomes remain missing rather than incorrect. Main-study hierarchical modeling, power simulation, and preregistration remain gates before confirmatory inference.

CodeQL is verified available and usable for this project (checked 2026-11-23): the free CLI explicitly permits academic research under the [GitHub CodeQL Terms](https://github.com/github/codeql-cli-binaries/blob/main/LICENSE.md); release our template corpus under an OSI license as well, never generate databases for CI/CD, and never redistribute the CLI binary. Verified reproduction and template constraints are recorded in [dataset notes](docs/agents/dataset.md); note `py/file-not-closed` currently rejects the cross-helper smoke layout, leaving the resource families pending redesign. Do not substitute a local suspicious-call checker for cross-fragment SQL/resource coverage.

Pinned Pylint reproduction for the call-argument candidate:

```sh
.venv/bin/python -m experiment.src.reference --tasks experiment/runs/offline-smoke/tasks.jsonl --output-dir experiment/runs/reference-pylint
.venv/bin/python -m experiment.src.validate --tasks experiment/runs/offline-smoke/tasks.jsonl --rendered experiment/runs/offline-smoke/rendered.jsonl --analyzers experiment/runs/reference-pylint/analyzers.jsonl --output experiment/runs/reference-pylint/validation.jsonl
```

Pylint 4.0.4 reproduces E1121 at `consumer.py:4` on the buggy source and no finding on the repair. This verifies one rule/template, and does not accept the task or verify other families. Invocation records, raw output, normalized JSON, exact reconstructed sources, and hashes are retained. The runner uses fresh source directories so stale files cannot change import resolution.
