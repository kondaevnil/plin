# Protocol deviations (recorded 2026-11-23)

Decisions for the OpenAI pilot on the live-report branch. These update the original five-family mechanical pilot.

1. **Pilot allocation.** The active corpus has 72 candidates across six families, with 12 instantiations per family at the approximately 8,000-token context length. The resource family studies transfer of ownership from a file-opening helper to the caller. The original exception-path fixture remains unsupported by the pinned analyzer.
2. **Independent source approval.** The OpenAI pilot retains the pinned-analyzer switch and witness checks and requires a separate human approval bound to the two exact source hashes for every submitted task.
3. **Human scoring.** The OpenAI pilot uses human adjudication for detection, explanation, citations, and false allegations. Location and citation proxies remain available for offline integration checks.
4. **One template lineage per family.** Twelve instantiations per family rename identifiers and literals and resample distractors. Near/far comparisons are exploratory and conditional on the sampled lineages. The template is the top-level bootstrap unit.
5. **Model revisions.** The configured GPT-4.1 models were unavailable to the project. GPT-6 Sol and GPT-6 Luna passed authenticated Chat Completions checks with disabled reasoning and temperature 0. Only aliases were available. Store both requested and returned model IDs and describe revision drift as a limitation.
6. **Confirmatory power.** The paired pilot and Holm-adjusted tests do not establish the main-study power target. Main-study confirmation requires additional template lineages and a preregistered design.

The pilot retains source invariance, layout bands, quartet integrity, no-answer-marker exclusion, mock/live separation, run-hash binding, cost ceilings, and deterministic reporting.

The upstream GLM half switched from GLM-5.3 to GLM-4.6 and GLM-4.5 Air after the probes found that reasoning exhausted the 4,096-token output limit. The runner also accepts one optional Markdown fence around the frozen JSON schema.
