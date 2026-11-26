# PR #17 outcome correction

The retrospective review covers all 1,808 usable main-run responses, including 905 repaired and 903 buggy inputs. The 64 unavailable responses remain outside the observed denominators. A single assistant applied the rubric while viewing request IDs, label, family and response content, with model, length, position and background hidden. These verdicts are provisional pending human adjudication. The original mechanical results are archived at the [PR #17 merge](https://github.com/kondaevnil/plin/pull/17).

## Target verdicts

Count a finding only when the answer explicitly alleges the annotated defect on the supplied code path and explains how it arises. Assess the explanation together with the identified code path and citations. A matching category or span alone is insufficient. Safety explanations, unrelated issues, unresolved contradictions, and claims contingent on different source code do not count. The same allegation threshold applies to both labels. A supported allegation on buggy source is a detection. An allegation on repaired source is a false alarm if its reasoning asserts a concrete premise that the repair invalidates.

| Family | Required allegation and rationale |
| --- | --- |
| SQL injection | Request-controlled input is incorporated into the executed SQL text without binding. A placeholder with a separately bound value is safe for this target. |
| Wrong call arguments | The call passes two positional arguments and the resolved callee accepts one. The repair accepts both arguments. |
| File leak | The actual file opened from disk is left without explicit cleanup on the reported path. An unqualified open file handle or file descriptor can identify the target when the answer says it remains open on the supplied path and explains the missing cleanup. Reports about `StringIO`, generic file-like objects or an unspecified closable resource alone are insufficient. |

The review covers target recall and target false alarms. It leaves unrelated findings, issue precision and the protocol's separate strict endpoint ungraded. The citation field records a separate other-fragment citation on a counted finding. Tuning used the historical mechanical rubric.

## Controls and revised outcomes

| Control or check | Mechanical | Semantic |
| --- | ---: | ---: |
| Luna's seven repaired SQL answers explaining safe binding | 7 false alarms | 0 false alarms |
| Sol's repaired file cases about `StringIO` | 154/154 false alarms | 0/154 false alarms |
| Luna's repaired file cases | 122/143 false alarms | 8/143 false alarms |
| Luna's buggy file cases | 141/146 detections | 136/146 detections |
| All usable buggy SQL and wrong-call cases | 554 detections | 554 detections |

The file-leak controls include an explicit claim that the helper leaves the disk file open on repaired source. It counts as a false alarm. A claim about an unclosed `StringIO` alone does not. Five buggy Luna answers about a generic resource fail the disk-handle criterion. All 24 originally significant false-alarm comparisons fall above the adjusted threshold. The three original significant recall contrasts remain and involve the same far-position 64K wrong-call core. No length or position contrast reaches the adjusted threshold. See the [corrected report](../../../reports/openai-long-context.tex) and [all cell metrics and paired tests](../../../reports/openai-long-context-results.json).

## Replay

Run from the repository root with the private PR #17 run directory. `request_id` identifies the logical request, `response_hash` binds the verdict to the exact saved response, and `finding_index` is a zero-based index in its parsed `bugs` array. Every usable response requires a verdict and a rationale. A human review can supply a replacement artifact with one verdict per request. The public artifacts omit raw responses.

```sh
python -m experiment.src.long_context_analysis \
  --root experiment/runs/openai-long-context \
  --adjudications experiment/results/openai-long-context/adjudications.jsonl \
  --output experiment/runs/openai-long-context/semantic-analysis
```

Use `--mechanical-baseline` in place of `--adjudications` to recover the historical proxy metrics. Both runs are offline. The `outcome_scoring` metadata records the method, hashes and human-review status.
