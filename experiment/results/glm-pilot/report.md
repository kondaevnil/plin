# Evidence relocation: exploratory outcome report

Scored artifact hash: `fe979c3cc819516430e58c68e24fe4d84d56ab52e1eabffe5934d93cb3863a45`.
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

Tasks: 60; templates: 5; excluded quartets: 0; pending reviews: 45.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | 1.0000 (45) | 0.7333 (45) | 0.6604 (53) | 0.6429 | 0.7200 |
| near | 0.9796 (49) | 0.7551 (49) | 0.7083 (48) | 0.6392 | 0.7328 |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p | Holm p | Significant | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 46 / 60 | 33 | 1 | 0 | 12 | -0.0217 | [-0.06666666666666667, 0.0] | 1.0000 | 1.0000 | no | [-0.18333333333333332, 0.13333333333333333] |
| ordinary | 38 / 60 | 38 | 0 | 0 | 0 | 0.0000 | [0.0, 0.0] | 1.0000 | 1.0000 | no | [-0.23333333333333334, 0.2] |
| strict | 38 / 60 | 29 | 2 | 0 | 7 | -0.0526 | [-0.125, 0.0] | 0.5000 | 1.0000 | no | [-0.25, 0.18333333333333332] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 0; missing requests: 0; invalid outputs: 45 (rate 0.1875).
Estimated cost: 0.8876; known estimate: 0.8876; attempts with unknown cost: 0.
Mean total transport time/request: 41.0679 seconds.
Double-reviewed responses: 0; exact annotation agreement: pending.

## glm-4.6 — live, repetition 0

Tasks: 60; templates: 5; excluded quartets: 0; pending reviews: 17.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | 1.0000 (59) | 1.0000 (59) | 0.1923 (52) | 0.9099 | 0.9219 |
| near | 1.0000 (59) | 1.0000 (59) | 0.2264 (53) | 0.8929 | 0.9077 |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p | Holm p | Significant | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 47 / 60 | 9 | 0 | 1 | 37 | 0.0213 | [0.0, 0.06666666666666667] | 1.0000 | 1.0000 | no | [-0.15, 0.1] |
| ordinary | 58 / 60 | 58 | 0 | 0 | 0 | 0.0000 | [0.0, 0.0] | 1.0000 | 1.0000 | no | [-0.016666666666666666, 0.016666666666666666] |
| strict | 58 / 60 | 58 | 0 | 0 | 0 | 0.0000 | [0.0, 0.0] | 1.0000 | 1.0000 | no | [-0.016666666666666666, 0.016666666666666666] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 0; missing requests: 0; invalid outputs: 17 (rate 0.0708).
Estimated cost: pending; known estimate: 1.5142; attempts with unknown cost: 5.
Mean total transport time/request: 28.2027 seconds.
Double-reviewed responses: 0; exact annotation agreement: pending.

## Limitations and remaining gates

- Mock output is a plumbing test and provides no evidence about model performance.
- Exact McNemar is exploratory; template clustering violates its independent-pair assumption.
- Percentile intervals resample templates within family, then tasks, preserving all models and conditions together; few templates can produce degenerate intervals.
- Main mixed-effects inference, cross-model contrasts and pilot-informed power simulation remain unimplemented.
- Issue recall/F1 require a complete issue-level oracle and remain unavailable; target-presence F1 is a sample classification metric.
- Entirely unattempted requests require the expected-request manifest at scoring; observed rows alone cannot reveal absent tasks/models.
- Report composition/validation/provenance and examples require review of dataset and inference artifacts alongside this outcome report.

Methods: [exact McNemar](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html); [main mixed-effects model reference](https://lme4.github.io/lme4/reference/glmer.html).
