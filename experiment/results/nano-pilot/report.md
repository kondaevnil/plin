# Evidence relocation: exploratory outcome report

Scored artifact hash: `284c28e0b87b9fe605c72451c477dffbf8b97a33b27cac375054b03112c3fb10`.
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

## gpt-5.4-nano — live, repetition 0

Tasks: 60; templates: 5; excluded quartets: 0; pending reviews: 24.

| Condition | Ordinary recall (n) | Strict recall (n) | Target FPR (n) | Presence accuracy | Presence F1 |
| --- | --- | --- | --- | --- | --- |
| far | 0.8545 (55) | 0.8364 (55) | 0.6154 (52) | 0.6262 | 0.7015 |
| near | 0.7963 (54) | 0.7778 (54) | 0.5818 (55) | 0.6055 | 0.6667 |

| Endpoint | Pairs / expected | Both | Near only | Far only | Neither | Far − near | Bootstrap 95% CI | Exact p | Holm p | Significant | Missing-outcome bounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fpr | 47 / 60 | 28 | 0 | 1 | 18 | 0.0213 | [0.0, 0.06666666666666667] | 1.0000 | 1.0000 | no | [-0.08333333333333333, 0.13333333333333333] |
| ordinary | 49 / 60 | 35 | 4 | 8 | 2 | 0.0816 | [-0.0425531914893617, 0.2037037037037037] | 0.3877 | 1.0000 | no | [-0.03333333333333333, 0.15] |
| strict | 49 / 60 | 33 | 5 | 9 | 2 | 0.0816 | [-0.058823529411764705, 0.21739130434782608] | 0.4240 | 1.0000 | no | [-0.03333333333333333, 0.15] |

For FPR, table entries represent a target false allegation rather than a correct answer.

Transport failures: 0; missing requests: 0; invalid outputs: 24 (rate 0.1000).
Estimated cost: 0.6123; known estimate: 0.6123; attempts with unknown cost: 0.
Mean total transport time/request: 8.6869 seconds.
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
