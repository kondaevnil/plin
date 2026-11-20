# Analysis plan

Frozen before live inference. This plan covers the research loop. The broader six-family protocol in experiment-plan.md requires a separate sample-size decision.

## Layout and endpoints

The executable smoke protocol uses the following settings:

```json
{"target_tokens":8000,"near_distance":[0.05,0.125],"far_distance":[0.65,0.8],"a_anchor":0.875,"anchor_tolerance":0.015,"length_tolerance":0.005}
```

Percentages refer to start-to-start distance divided by rendered code tokens, excluding instructions. A's anchor and B's requirement to precede A leave a finite prefix for B. The Google Docs overview's ~87.5% far target would put B at the very start at a nominal 87.5% A anchor. This branch uses the explicit 65–80% band from experiment-plan.md. The chosen intervention includes B's absolute position. Keep the same files and prompt within each pair. Use a total code length near 8,000 and at most 0.5% near/far difference.

For each task, model and condition, estimate a rate from usable repeats. Compute far minus near for strict target detection on buggy contexts and target false positives on clean contexts. Average the two fixed models equally within each task, then average tasks equally. Task is the cluster. Each model also gets a separate descriptive estimate. Distinct tasks sharing a template are not independent replicates for confirmation. Confirmatory use requires independent lineages or an explicitly revised lineage-cluster design.

Use a two-sided task-level Student t interval on the observed task contrasts for each endpoint, with Bonferroni allocation of family alpha 0.05 (97.5% per endpoint). Reject a zero contrast only when its adjusted interval excludes zero. Require at least two complete tasks for an interval, report it as exploratory in the smoke test, and assess simulated null coverage before confirmation. The grid targets 80% marginal power for **each** endpoint at an absolute 0.10 change under conservative inputs. Joint power needs a justified cross-endpoint dependence model. Near/far precision, accuracy, recall, F1, similarly scoped false positives, and model-specific estimates are descriptive.

## Sampling and scoring

Use five independent requests per task, label, condition and model for the variance pilot. Provider-default sampling settings and max 2,048 completion tokens (including reasoning where billed), without an API seed. The scheduler uses seed 42. Preserve model snapshots, full raw responses, resolved settings and attempts. Responses are one shot. Only retry transport errors with the same payload and retain all attempts. Record the provider-default setting and returned model ID. Freeze the final N and K before the confirmatory run and use new requests. Budget accounts for pilot, subsequent runs and retries together.

Use the frozen JSON schema. Blind human reviewers to model, distance and label where possible with opaque IDs and source evidence stripped of order and expected answers. Require an exact supported location, explanation and relation for strict detection. On clean cases mark allegations of the target separately from unrelated findings. Use two human reviews and a separate conflict adjudication. The author cannot provide independent dataset approval.

Unparseable responses, transport failures and unresolved reviews remain missing. Estimate rates from usable repetitions, align on tasks with both distances for both models within each endpoint, and report denominators. Show all-attempt worst-case bounds by assigning missing far/near outcomes in opposite directions. Exclude an entire task if independent adjudication finds a corpus error. Report the exclusion and operational costs. Use no effect estimate to select cases, settings or statistical tests. Pilot reports give per-case rates, conditional Bernoulli variance, between-case variance and ICC, plus parse failure rate. Pilot variance is uncertain with tiny N. Include conservative sensitivity scenarios in planning.
