# Research loop progress

| Item | Status | Evidence or exact dependency | Date |
| --- | --- | --- | --- |
| 1. Reconcile near/far ranges | DONE | [Committed plan](../research/analysis-plan.md) and smoke-config drift test | 2026-11-20 |
| 2. Construct Scrapy quartet | DONE | [Reproduction commands](../research/review-packet.md). Actual near distances ~10–11%, far ~73%, 8,192–8,258 reference tokens | 2026-11-20 |
| 3. Run static analyzer | DONE | E1101 appears at caller.py:17 on buggy code and is absent on clean code. Two controls switch E1121 and E1120. [Evidence](../research/review-packet.md) | 2026-11-20 |
| 4. Admit three tasks | BLOCKED-HUMAN | A non-author must submit hash-bound source review JSONL for each of the three structural candidates. [Format](../research/review-packet.md) [Issue #10](https://github.com/kondaevnil/plin/issues/10) | 2026-11-20 |
| 5. Pin two models | BLOCKED-OTHER | The account lists GPT-5.5 and GPT-6 Luna. The GPT-5.5 snapshot returned 404, and an immutable Luna revision was not verified. Provide two accessible immutable IDs, or approve a smoke-only alias deviation. [Model details](../research/runbook.md) [Issue #11](https://github.com/kondaevnil/plin/issues/11) | 2026-11-20 |
| 6. Variance pilot | BLOCKED-HUMAN | Requires item 4 approvals and item 5 model verification, then two independent response labels per usable request. Budgeted for 120 calls. [Runbook](../research/runbook.md) [Issue #12](https://github.com/kondaevnil/plin/issues/12) | 2026-11-20 |
| 7. Sample-size recommendation | BLOCKED-HUMAN | Simulation and sensitivity recommendation are complete. Refit planning scenarios after the item 6 labels. [Grid](../research/sample-size.md) [Issue #14](https://github.com/kondaevnil/plin/issues/14) | 2026-11-20 |
| 8. Exploratory smoke | BLOCKED-HUMAN | Review the pilot, freeze sampling, then use 24 new calls within the remaining budget. [Runbook](../research/runbook.md) [Issue #15](https://github.com/kondaevnil/plin/issues/15) | 2026-11-20 |
| 9. Adjudication packets | DONE | Blind CSV export and source-evidence instructions are ready. Verified on 120 mock responses. Live sheet awaits pilot outputs. [Runbook](../research/runbook.md) | 2026-11-20 |
| 10. Adjudicated analysis | BLOCKED-HUMAN | Provide two independent human review rows per usable response and resolve disagreements. The repeat-aware analysis has been rehearsed with pending labels. [Plan](../research/analysis-plan.md) [Issue #13](https://github.com/kondaevnil/plin/issues/13) | 2026-11-20 |

Live generation calls: 0. API generation spend: $0. Model metadata checks did not run inference. No near/far outcome has been measured. Scope deviation: the current smoke set covers structural defects. It cannot establish coverage of the security or resource families.
