# Sample size and repeat count

Status on 2026-11-20. The variance pilot is waiting on admission reviews and model version verification. The numbers below are sensitivity calculations. No variance component has been estimated from live responses.

Run the grid with:

```sh
python -m experiment.src.power --config experiment/configs/power-sensitivity.json \
  --output experiment/runs/research-smoke/power-grid.json
```

The simulation uses independent tasks with a shared latent baseline across the two models and a random distance contrast. Conditional on the task probabilities, each request is an independent Bernoulli draw. The simulated analysis uses the preregistered task-level t interval at alpha 0.025 per endpoint. The design has 4,000 simulations per grid point and endpoint, 0.10 absolute contrast, detection contrast SD 0.20 and false-positive contrast SD 0.14. These SDs are illustrative common task effects, not estimates or statistical upper confidence limits. The simulation assumes all responses are usable. Recompute with conservative, pilot-informed scenarios and allow for missing or excluded tasks before selecting a confirmatory design.

| Tasks | Repeats | Detection power | FPR power | Detection mean CI width | Estimated reserve |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 5 | 4.1% | 3.7% | 1.881 | $6.36 |
| 48 | 1 | 17.5% | 22.8% | 0.338 | $20.35 |
| 48 | 5 | 53.7% | 72.4% | 0.192 | $101.75 |
| 48 | 12 | 69.6% | 91.2% | 0.161 | $244.19 |
| 192 | 1 | 66.8% | 78.2% | 0.165 | $81.40 |
| 256 | 1 | 81.8% | 89.5% | 0.143 | $108.53 |

On this tested grid, the cheapest row whose marginal power for both outcomes clears 80% even after subtracting 1.96 Monte Carlo standard errors is 256 tasks and one repeat. That row's null rejection rates are 2.4% and 2.5%. The $108.53 reserve uses the measured costs of three contexts scaled to the grid with no retries. It excludes pilot costs and is not a minimum across untested designs or a price quote for a future corpus. Joint power is unestimated.

For a case-level rate, total variance is the between-case variance plus expected conditional Bernoulli variance divided by K. For a paired two-model contrast the conditional term is bounded above by 0.5/(2K). The task-contrast variance floor is untouched by repeats. With detection contrast SD 0.20, that floor is 0.04, while the conditional bound drops from 0.25 at K=1 to 0.05 at K=5 and 0.021 at K=12. Adding independent tasks reduces both contributions to the study mean. More repeats can improve measurement at fixed N, but are a poor substitute for new tasks.

Keep K=5 for variance estimation and treat a subsequent three-task K=1 run as an exploratory engineering smoke. The measured-token planning reserves are $6.3592 and $1.2718 respectively, or $7.6310 total with no retries. The $10 cap cannot support the illustrated confirmatory design. After live adjudication, update the planning assumptions and reassess power and precision. Leave confirmatory N and K unset until then.
