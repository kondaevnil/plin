# Evidence relocation: exploratory outcome report

Scored artifact hash: `17465a273d3269d1f24512be15965267aae3eb91fb19be008bedc35ea09d084c`.
Hierarchical bootstrap: 10000 resamples; seed 20261111.

These results describe the tested relocation of evidence and its absolute position. Confirmatory main-study analysis remains gated.

## Candidate dataset validation

Base tasks: 60; rendered contexts: 240; accepted: 60.
Families: command_injection: 12, incompatible_override: 12, path_injection: 12, sql_injection: 12, wrong_call_arguments: 12.
Reference context lengths: 7766–7848 tokens.

| Task | Analyzer target reproduced | Witness tests | Accepted | Rejection reasons |
| --- | --- | --- | --- | --- |
| comm_p01 | True | True | True |  |
| comm_p02 | True | True | True |  |
| comm_p03 | True | True | True |  |
| comm_p04 | True | True | True |  |
| comm_p05 | True | True | True |  |
| comm_p06 | True | True | True |  |
| comm_p07 | True | True | True |  |
| comm_p08 | True | True | True |  |
| comm_p09 | True | True | True |  |
| comm_p10 | True | True | True |  |
| comm_p11 | True | True | True |  |
| comm_p12 | True | True | True |  |
| inco_p01 | True | True | True |  |
| inco_p02 | True | True | True |  |
| inco_p03 | True | True | True |  |
| inco_p04 | True | True | True |  |
| inco_p05 | True | True | True |  |
| inco_p06 | True | True | True |  |
| inco_p07 | True | True | True |  |
| inco_p08 | True | True | True |  |
| inco_p09 | True | True | True |  |
| inco_p10 | True | True | True |  |
| inco_p11 | True | True | True |  |
| inco_p12 | True | True | True |  |
| path_p01 | True | True | True |  |
| path_p02 | True | True | True |  |
| path_p03 | True | True | True |  |
| path_p04 | True | True | True |  |
| path_p05 | True | True | True |  |
| path_p06 | True | True | True |  |
| path_p07 | True | True | True |  |
| path_p08 | True | True | True |  |
| path_p09 | True | True | True |  |
| path_p10 | True | True | True |  |
| path_p11 | True | True | True |  |
| path_p12 | True | True | True |  |
| sql_p01 | True | True | True |  |
| sql_p02 | True | True | True |  |
| sql_p03 | True | True | True |  |
| sql_p04 | True | True | True |  |
| sql_p05 | True | True | True |  |
| sql_p06 | True | True | True |  |
| sql_p07 | True | True | True |  |
| sql_p08 | True | True | True |  |
| sql_p09 | True | True | True |  |
| sql_p10 | True | True | True |  |
| sql_p11 | True | True | True |  |
| sql_p12 | True | True | True |  |
| wron_p01 | True | True | True |  |
| wron_p02 | True | True | True |  |
| wron_p03 | True | True | True |  |
| wron_p04 | True | True | True |  |
| wron_p05 | True | True | True |  |
| wron_p06 | True | True | True |  |
| wron_p07 | True | True | True |  |
| wron_p08 | True | True | True |  |
| wron_p09 | True | True | True |  |
| wron_p10 | True | True | True |  |
| wron_p11 | True | True | True |  |
| wron_p12 | True | True | True |  |

## glm-4.5-air — live, repetition 0

Tasks: 60; templates: 5; excluded quartets: 0; pending reviews: 79.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | 1.0000 (36) | 0.8611 (36) | 0.6458 (48) | 0.6310 | 0.6990 |
| near | 0.9730 (37) | 0.9189 (37) | 0.6750 (40) | 0.6364 | 0.7200 |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p (exploratory) | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 38 / 60 | 26 | 1 | 0 | 11 | -0.0263 | [-0.08108108108108109, 0.0] | 1.0000 | [-0.26666666666666666, 0.26666666666666666] |
| ordinary | 27 / 60 | 27 | 0 | 0 | 0 | 0.0000 | [0.0, 0.0] | 1.0000 | [-0.38333333333333336, 0.4] |
| strict | 27 / 60 | 25 | 2 | 0 | 0 | -0.0741 | [-0.17857142857142858, 0.0] | 0.5000 | [-0.43333333333333335, 0.35] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 0; missing requests: 0; invalid outputs: 79 (rate 0.3292).
Estimated cost: 0.8876; known estimate: 0.8876; attempts with unknown cost: 0.
Mean total transport time/request: 41.0679 seconds.
Double-reviewed responses: 0; exact annotation agreement: pending.

## glm-4.6 — live, repetition 0

Tasks: 60; templates: 5; excluded quartets: 0; pending reviews: 83.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | 1.0000 (41) | 1.0000 (41) | 0.1842 (38) | 0.9114 | 0.9213 |
| near | 1.0000 (44) | 1.0000 (44) | 0.2059 (34) | 0.9103 | 0.9263 |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p (exploratory) | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 28 / 60 | 6 | 0 | 0 | 22 | 0.0000 | [0.0, 0.0] | 1.0000 | [-0.43333333333333335, 0.36666666666666664] |
| ordinary | 32 / 60 | 32 | 0 | 0 | 0 | 0.0000 | [0.0, 0.0] | 1.0000 | [-0.31666666666666665, 0.26666666666666666] |
| strict | 32 / 60 | 32 | 0 | 0 | 0 | 0.0000 | [0.0, 0.0] | 1.0000 | [-0.31666666666666665, 0.26666666666666666] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 0; missing requests: 0; invalid outputs: 83 (rate 0.3458).
Estimated cost: pending; known estimate: 1.5142; attempts with unknown cost: 5.
Mean total transport time/request: 28.2027 seconds.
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
