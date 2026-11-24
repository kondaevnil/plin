# Evidence relocation: exploratory outcome report

Scored artifact hash: `fd6bb9645ebff5ddee4e9d729d1ac15fc9d1b458a07f86706157ec7ecc8a00b1`.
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

## glm-4-32b-0414-128k — live, repetition 0

Tasks: 60; templates: 5; excluded quartets: 0; pending reviews: 53.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | 0.8889 (27) | 0.3704 (27) | 0.7857 (28) | 0.5455 | 0.6575 |
| near | 0.9459 (37) | 0.3243 (37) | 0.6889 (45) | 0.5976 | 0.6796 |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p | Holm p | Significant | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 19 / 60 | 15 | 0 | 0 | 4 | 0.0000 | [0.0, 0.0] | 1.0000 | 1.0000 | no | [-0.4, 0.38333333333333336] |
| ordinary | 19 / 60 | 15 | 2 | 1 | 1 | -0.0526 | [-0.23529411764705882, 0.11764705882352941] | 1.0000 | 1.0000 | no | [-0.5666666666666667, 0.36666666666666664] |
| strict | 19 / 60 | 5 | 1 | 1 | 12 | 0.0000 | [-0.15, 0.14285714285714285] | 1.0000 | 1.0000 | no | [-0.4166666666666667, 0.5166666666666667] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 5; missing requests: 0; invalid outputs: 98 (rate 0.4170).
Estimated cost: pending; known estimate: 0.2282; attempts with unknown cost: 23.
Mean total transport time/request: 96.6056 seconds.
Double-reviewed responses: 0; exact annotation agreement: pending.

## glm-4.5-flash — live, repetition 0

Tasks: 60; templates: 5; excluded quartets: 0; pending reviews: 111.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | 1.0000 (23) | 0.8696 (23) | 0.5926 (27) | 0.6800 | 0.7419 |
| near | 0.9565 (23) | 0.8696 (23) | 0.5517 (29) | 0.6731 | 0.7213 |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p | Holm p | Significant | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 15 / 60 | 8 | 0 | 0 | 7 | 0.0000 | [0.0, 0.0] | 1.0000 | 1.0000 | no | [-0.5166666666666667, 0.55] |
| ordinary | 8 / 60 | 8 | 0 | 0 | 0 | 0.0000 | [0.0, 0.0] | 1.0000 | 1.0000 | no | [-0.6, 0.6333333333333333] |
| strict | 8 / 60 | 7 | 1 | 0 | 0 | -0.1250 | [-0.4, 0.0] | 1.0000 | 1.0000 | no | [-0.6166666666666667, 0.6166666666666667] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 100; missing requests: 0; invalid outputs: 38 (rate 0.2714).
Estimated cost: pending; known estimate: 0.0014; attempts with unknown cost: 345.
Mean total transport time/request: 64.8627 seconds.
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
