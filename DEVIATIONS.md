# Protocol deviations (recorded 2026-11-23)

Decisions for the OpenAI pilot on the live-report branch. These update the original five-family mechanical pilot.

1. **Pilot allocation.** The active corpus has 72 candidates across six families, with 12 instantiations per family at the approximately 8,000-token context length. The resource family studies transfer of ownership from a file-opening helper to the caller. The original exception-path fixture remains unsupported by the pinned analyzer.
2. **Automated source review.** The OpenAI replication requires the pinned-analyzer switch, runtime witness checks, and a separate GPT-6.1 Sol verdict bound to the exact buggy and repaired source hashes. No human reviewed the source trees. Audit findings prompted repairs to four shared distractor modules.
3. **Mechanical outcome scoring.** The OpenAI replication keeps Jamila's mechanical location and category metric and citation proxy. Explanation semantics and off-target findings remain unadjudicated.
4. **One template lineage per family.** Twelve instantiations per family rename identifiers and literals and resample distractors. Near/far comparisons are exploratory and conditional on the sampled lineages. The template is the top-level bootstrap unit.
5. **Model revisions.** The configured GPT-4.1 models were unavailable to the project. GPT-6 Sol and GPT-6 Luna passed authenticated Chat Completions checks with disabled reasoning, a 4,096-token output cap, and provider-default temperature and verbosity. Only aliases were available. Store both requested and returned model IDs and describe revision drift as a limitation.
6. **Confirmatory power.** The paired pilot and Holm-adjusted tests do not establish the main-study power target. Main-study confirmation requires additional template lineages and a preregistered design.

The pilot retains source invariance, layout bands, quartet integrity, no-answer-marker exclusion, mock/live separation, run-hash binding, cost ceilings, and deterministic reporting.

The upstream GLM half switched from GLM-5.3 to GLM-4.6 and GLM-4.5 Air after the probes found that reasoning exhausted the 4,096-token output limit. The runner also accepts one optional Markdown fence around the frozen JSON schema.

Scoring uses the upstream line-span normalization and task-level category lookup from e598d42. Saved raw model text and original parser statuses are retained. A derived scoring input records the newer parse dispositions. The current parser also normalizes single-line arrays (`[5]` to `[5, 5]`); after all accommodations the GLM parse rate is 418/480 (87%), with the remaining 62 mostly `finish: length` truncations at the 4096 cap.

## OpenAI long-context study

The 32K and 64K arms reuse one verified pair in each of three defect families and place the evidence near 15%, 50% or 85% of the ordered source. Pinned analyzers and witnesses establish the target switch. GPT-6.1 Sol reviews each checksum-pinned background with the targets and the safe distractors. The original PR #17 and tuning rounds used mechanical target recall and target false alarms. The [retrospective target rescore](experiment/results/openai-long-context/README.md) applies explanation-based verdicts to the main run and retains matching by donor project. Its single assistant review is provisional pending human adjudication. The 8K results supply historical context only.

The four held-out pilot rounds increased safe lookalikes while keeping the defect mechanisms fixed. The final pilot still showed saturation in some cells. Admission reserves a balanced block for each background under the $100 ceiling. Outcomes use the current single-line span normalizer on saved completions and retain the run-time parse dispositions. The report records usable counts, source exclusions, spend, and the difference between the planned and funded allocations.

## Repository snapshot pilot

This separate exploratory mode uses historical source and a code-review prompt scoped to structural correctness and resource management. It changes file order and whole-file request boundaries without introducing repaired twins. The accepted Toolz cohort has two diagnostics of the same Pylint family, both with sufficient evidence in one chunk. The independent source review is hash-bound and automated. The offline fixture includes split and unknown-evidence cases to test reporting and leaves the real split-evidence contrast unavailable. The [repository pilot runbook](experiment/repository-pilot/RUNBOOK.md) defines the contrasts, reference, budget, and replay procedure.
