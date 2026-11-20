# Evidence relocation: exploratory outcome report

Scored artifact hash: `28b8aeccb782784e4f43ae43d24caa21f0d81798fab9fb51c610a7a73f336d5a`.
Hierarchical bootstrap: 10000 resamples; seed 20261111.

These results describe the tested relocation of evidence and its absolute position. Confirmatory main-study analysis remains gated.

## Candidate dataset validation

Base tasks: 3; rendered contexts: 12; accepted: 0.
Families: file_leak_exception: 1, sql_injection: 1, wrong_call_arguments: 1.
Reference context lengths: 8054–8100 tokens.

| Task | Analyzer target reproduced | Independent review | Accepted | Rejection reasons |
| --- | --- | --- | --- | --- |
| sql_001 | False | False | False | Repetitive synthetic distractors must be replaced and reviewed before research inference; independent_review; reference_analyzer; research_candidate_ready |
| call_001 | True | False | False | Repetitive synthetic distractors must be replaced and reviewed before research inference; independent_review; research_candidate_ready |
| resource_001 | False | False | False | Repetitive synthetic distractors must be replaced and reviewed before research inference; independent_review; reference_analyzer; research_candidate_ready |

## mock-a — mock, repetition 0

**MOCK: integration artifacts only; no model performance conclusion.**

Tasks: 3; templates: 3; excluded quartets: 0; pending reviews: 12.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | pending (0) | pending (0) | pending (0) | pending | pending |
| near | pending (0) | pending (0) | pending (0) | pending | pending |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p (exploratory) | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 0 / 3 | 0 | 0 | 0 | 0 | pending | None | pending | [-1.0, 1.0] |
| ordinary | 0 / 3 | 0 | 0 | 0 | 0 | pending | None | pending | [-1.0, 1.0] |
| strict | 0 / 3 | 0 | 0 | 0 | 0 | pending | None | pending | [-1.0, 1.0] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 0; missing requests: 0; invalid outputs: 0 (rate 0.0000).
Estimated cost: 0; known estimate: 0; attempts with unknown cost: 0.
Mean total transport time/request: 0.0008 seconds.
Double-reviewed responses: 0; exact annotation agreement: pending.

## mock-b — mock, repetition 0

**MOCK: integration artifacts only; no model performance conclusion.**

Tasks: 3; templates: 3; excluded quartets: 0; pending reviews: 12.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | pending (0) | pending (0) | pending (0) | pending | pending |
| near | pending (0) | pending (0) | pending (0) | pending | pending |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p (exploratory) | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 0 / 3 | 0 | 0 | 0 | 0 | pending | None | pending | [-1.0, 1.0] |
| ordinary | 0 / 3 | 0 | 0 | 0 | 0 | pending | None | pending | [-1.0, 1.0] |
| strict | 0 / 3 | 0 | 0 | 0 | 0 | pending | None | pending | [-1.0, 1.0] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 0; missing requests: 0; invalid outputs: 0 (rate 0.0000).
Estimated cost: 0; known estimate: 0; attempts with unknown cost: 0.
Mean total transport time/request: 0.0008 seconds.
Double-reviewed responses: 0; exact annotation agreement: pending.

## Limitations and remaining gates

- Mock output is a plumbing test and provides no evidence about model performance.
- Exact McNemar is exploratory; template clustering violates its independent-pair assumption.
- Percentile intervals resample templates within family, then tasks, preserving all models and conditions together; few templates can produce degenerate intervals.
- Main mixed-effects inference, model contrasts, Holm correction and pilot-informed power simulation are not implemented; main-study confirmation is blocked.
- Issue recall/F1 require a complete issue-level oracle and remain unavailable; target-presence F1 is a sample classification metric.
- Entirely unattempted requests require the expected-request manifest at scoring; observed rows alone cannot reveal absent tasks/models.
- Report composition/validation/provenance and examples require review of dataset and inference artifacts alongside this outcome report.

Methods: [exact McNemar](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html); [main mixed-effects model reference](https://lme4.github.io/lme4/reference/glmer.html).
