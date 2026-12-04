# Repository snapshot pilot

Mode **fixture**
Snapshot `e795c9ddf561357e549fe10f14cecf9f479a7128`
Plan `4faae3e1ae6306fe06b7768371e0ef29d7ba149b2ce508e1637daca8a318bd59`

Fixture outcomes exercise the workflow. They provide no measure of detector performance.

Complete passes **A, B1, C**
Incomplete passes **B2, A2**

| Pass | Failed attempts | Final request states | Rejected findings | Input / output tokens | Observed attempt cost | Recall [bounds] | Precision [bounds] | Insufficient roots / ungrouped claims |
| --- | ---: | --- | ---: | --- | ---: | --- | --- | --- |
| A | 0 | ok=1 | 0 | 350 / 120 | $0.000000 | Unavailable [0.500, 0.750] | 0.600 [0.500, 0.667] | 1 / 0 |
| B1 | 1 | empty=1 | 0 | 350 / 120 | $0.000000 | 0.000 [0.000, 0.000] | Unavailable [Unavailable, Unavailable] | 0 / 0 |
| B2 | 0 | not_attempted=1 | 0 | — / — | $0.000000 | Unavailable [0.000, 1.000] | Unavailable [Unavailable, Unavailable] (partial) | 0 / 0 |
| C | 0 | ok=3 | 0 | 1050 / 360 | $0.000000 | 0.500 [0.500, 0.500] | 1.000 [1.000, 1.000] | 0 / 0 |
| A2 | 1 | truncated=1 | 0 | 350 / 120 | $0.000000 | Unavailable [0.000, 1.000] | Unavailable [Unavailable, Unavailable] (partial) | 0 / 0 |

Recall uses the frozen set. Precision uses unique semantically grouped claims with a definite verdict. Its bounds include grouped insufficient verdicts. A partial response contributes its valid findings. Rejected entries count separately and unresolved reference outcomes remain unknown.

## Paired reference outcomes

| Comparison | Both | Left only | Right only | Neither | Unknown |
| --- | --- | --- | --- | --- | --- |
| A/C | FIX-STREAM | FIX-CALL | FIX-MEAN | — | FIX-STATE |
| A/C · co_located (n=2) | FIX-STREAM | — | FIX-MEAN | — | — |
| A/C · split (n=1) | — | FIX-CALL | — | — | — |
| A/C · unknown (n=1) | — | — | — | — | FIX-STATE |
| A/B1 | — | FIX-CALL, FIX-STREAM | — | FIX-MEAN | FIX-STATE |
| A/B2 | — | — | — | — | FIX-CALL, FIX-MEAN, FIX-STATE, FIX-STREAM |
| A/A2 | — | — | — | — | FIX-CALL, FIX-MEAN, FIX-STATE, FIX-STREAM |

Known spend **$0.000000**. Held or unreconciled **$0.000000**.
Per-pass costs use available provider usage at frozen prices. The overall total includes reconciled spend.

A/A2 is one repeat at a fixed order. Interpret all contrasts within this snapshot.
