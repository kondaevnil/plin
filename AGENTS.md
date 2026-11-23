# Evidence relocation experiment

Controlled Python quartets measure whether moving necessary evidence changes LLM static-analysis detection. `experiment-plan.md` is the research protocol; implementation does not establish analyzer coverage or model performance.

- `experiment/src/`: generation → validation → serialization → inference → adjudicated scoring → analysis → report. Run modules with `python -m experiment.src.<module>`.
- `experiment/src/pipeline.py`: candidate-only offline smoke; `reference.py`: pinned Pylint reproduction with retained source/artifacts.
- `experiment/configs/`: stage and model settings; credentials come from environment only.
- `experiment/templates/`: private source templates and target annotations.
- `experiment/prompts/`: frozen model-facing review prompt.
- `experiment/tests/`: offline contract and behavioral tests.
- `docs/agents/contracts.md`: shared artifact contracts; read before changing module boundaries.
- `docs/agents/orchestration.md`: reusable work allocation, quality gates, current blockers.
- Root protocol/taxonomy documents remain authoritative; record deviations explicitly.

Commands: `python3 -m unittest discover -s experiment/tests -v`; installation and end-to-end commands live in `README.md`.

Near/far variants must reconstruct identical source trees and contain the identical block multiset. Private labels, target annotations, witness tests, and analyzer results never enter model requests. A custom checker is not an established reference analyzer. Task acceptance requires reproduced pinned analyzer evidence and separate source review. The OpenAI replication uses a hash-bound automated source audit and records that review type. Mechanical scores measure location/category matches and citation proxies. Human adjudication is required for claims about semantic correctness. Mock responses exercise plumbing only.

Before edits, search for reusable code and read only relevant module notes. Keep changes narrow, plain functions by default, comments for non-obvious reasons only. Validate at boundaries; never swallow failures. Test meaningful behavior, remove superseded code, and update affected notes. Parallel tasks own disjoint files; changes to shared contracts go through the orchestrator.
