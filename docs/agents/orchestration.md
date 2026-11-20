# Reusable orchestration plan

Read `AGENTS.md`, the relevant protocol sections, and `contracts.md` first. Orchestrator owns shared contracts, common I/O, configuration, integration tests, and final acceptance. Workers search for existing code before writing and state what they reused. Parallel workers never change another worker's files; propose contract changes to the orchestrator first.

| Workstream | Exclusive files | Dependencies | Acceptance |
| --- | --- | --- | --- |
| Dataset | `src/{generate,serialize,validate}.py`, `templates/*`, `tests/test_dataset.py`, `docs/agents/dataset.md` | Shared contracts | Three smoke candidates; identical near/far sources/blocks; measured layout; honest analyzer/review gates |
| Inference | `src/run.py`, `tests/test_run.py`, `docs/agents/inference.md` | Render/validation contracts | Offline mock; live preflight, budget, rate/concurrency, unchanged transport retries, resume, full trace |
| Evaluation | `src/{score,analyze,report}.py`, `tests/test_evaluation.py`, `docs/agents/evaluation.md` | Request/adjudication contracts | Human review boundary; strict vs ordinary metrics, complete pairs, clustered uncertainty, reproducible report |
| Integration | Everything else | All streams | Offline end-to-end run; negative gates; docs match executable commands |

Iteration procedure for future changes:
1. Orchestrator identifies protocol implications and changed artifact contracts. Freeze interfaces before parallel edits; assign one owner to shared changes.
2. Assign only affected workstreams, a bounded objective, explicit file ownership, relevant notes, and acceptance checks. Workers may proceed against contracts while dependencies are built.
3. Each worker returns files changed, reuse, commands/results, limitations, and protocol deviations. No paid API calls, credential discovery, claims of coverage, or dataset acceptance without evidence.
4. Orchestrator reviews every diff: smallest correct change; no duplicated logic; no abstraction without two concrete users; no redundant comments, unrelated changes, or stale notes. Return specific violations before acceptance.
5. Run targeted tests then one end-to-end artifact reconstruction. Freeze version/hashes only after gates pass. Record blockers explicitly; never substitute synthetic success for scientific verification.

Quality rules included in every brief: reuse before writing; no speculative layers; comments/docstrings only for non-obvious intent; narrow predictable diffs and short plain functions; boundary validation without silent exceptions; proportional behavioral tests; delete replaced code; maintain compact agent notes in the same change. Read only the index, relevant notes, and necessary code.

Research gates: candidates → source review + pinned analyzer reproduction → accepted smoke → 24 live smoke calls → double scoring → pilot coverage of all six families → 240 pilot calls → power/design freeze → main. Paid calls require verified models/prices and an explicit configured ceiling. Offline integration may precede scientific gates but cannot advance research status.

Initial constraints: no existing implementation or Git checkout; CodeQL/Pylint/uv not found on PATH at intake. Availability is a runtime preflight concern. Do not silently replace reference analyzers with a custom checker. Main hierarchical model/power confirmation must remain gated if not implemented and validated.

Handoff, 2026-11-11: all three workers delivered; orchestrator reviewed shared logic, pinned analyzer/config binding, source invariance, API journals, version isolation, missing costs and reviewer independence. Pylint 4.0.4 is now installed through the lockfile; E1121 reproduces buggy/clean switching across modules. Offline smoke produces 3 tasks / 12 contexts / 24 mock requests; 23 tests pass. Entry command: `python -m experiment.src.pipeline --output-dir experiment/runs/<new-run>`.

Next work packages, in dependency order:
1. Dataset agent: replace repetitive distractors; establish SQL/resource analyzer execution and framework/ownership models; source/license manifests; independent review packets. Acceptance: three scientifically accepted smoke quartets, not merely passing technical checks.
2. Inference agent: verify two actual model families/endpoints/native tokenizers/settings/prices and freeze a ceiling; execute 24 calls only after research gates pass. Evaluation agent: independent double scoring and adjudication of those responses.
3. Dataset agent: implement/verify all six pilot families with independent lineages and reviewed clean cases. Evaluation agent: add validated pilot-informed clustered power simulation and preregistered hierarchical main inference, contrasts and multiplicity correction before main generation/inference. Keep those tasks parallel only after revised interfaces freeze.

Reusable brief fields: objective; owned files; relevant notes/protocol sections; input/output contracts; current dependencies; acceptance commands; explicit limitations; quality rules quoted above. Require return of changed files, reused code, tests, deviations and blockers. Record the resolved research gate separately from code-delivery status.
