# GLM weak-model long-context salvage report

**Status: partial salvage of a failed benchmark round.** The strict long-context pipeline (source audit, tuning, usage-verified admission) ran for glm-4.5-flash and glm-4-32b-0414-128k at 32K/64K tokens, but the main phase coincided with sustained provider-side 429 throttling on the budget tiers: **873 of ~1,070 terminal requests were permanent 429 losses**, and the ledger halted dispatch on a 1% reservation overage (nominal-priced free model). The 32b additionally lost all JSON compliance at length (111/111 stop-responses unparseable). This report is a post-hoc salvage of the 153 completed stop-responses, parsed with the standard accommodations (fence stripping, line-span/single-line normalization).

## What the salvage shows

glm-4.5-flash detection of the planted bug, per cell (usable buggy responses; categories and ±3-line location windows as in the main scoring):

| length | position | detected/usable | clean false-alarm contexts |
|---|---|---|---|
| 32K | far | 3/3 | 0/1 |
| 32K | middle | 1/1 | 1/3 |
| 32K | near | 1/1 | 0/0 |
| 64K | far | 2/2 | 0/1 |
| 64K | middle | 1/1 | 0/0 |
| 64K | near | 5/5 | 0/0 |
| **total** | | **13/13** | **1/5** |

## Reading

- **Detection survives at the floor and at length**: every parseable buggy response from the flash model located the planted bug within the accepted window — consistent with the 8k finding that ordinary detection is the *last* capability to degrade.
- **Sample sizes are 1–5 per cell.** No position or distance comparison is statistically meaningful from this table. The only quantitative statement is that detection did not collapse at 32K/64K in the ~13 verifiable cases.
- The 32b produced **zero** parseable long-context responses; its JSON compliance does not survive 32K/64K contexts.
- Usage verification (prompt-token tolerance, zero reasoning tokens) is not applicable to z.ai's usage shape (no `completion_tokens_details` field); this is recorded as a deviation. The partner's OpenAI long-context round retains that control.

## Operational conclusion

Budget z.ai models cannot sustain the strict long-context pipeline at present: sustained 429 throttling permanently destroys ~70% of requests, the pre-4.5 generation loses JSON compliance at length, and nominal-priced free models trip the ledger's reservation-overrun halt on rounding-scale deviations. A credible weak-model long-context round needs either a higher provider tier, fewer/longer-spaced requests, or a gateway without aggressive throttling.

## Provenance

- Attempt journal: `attempts.jsonl` (5,040 attempts, 1,070 terminal) in `experiment/runs/lc-glm-weak-run2/`
- Audit verdicts: 40 approved / 18 rejected backgrounds (glm-4.6 reviewer)
- Measured spend: ~$1.51 (pilot rounds) + ~$0.20 (salvageable main attempts); upper-bound reservations for the unfunded remainder were cancelled by admission control
- Analysis and salvage: `experiment/tools/salvage_count.py`, `salvage_detect.py`
