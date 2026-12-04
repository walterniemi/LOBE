# CIA-001 results: full-v1 (discovery only)

1,240 engine searches and 626 referee searches, 2.56 billion reported nodes, about 13.5 minutes on 12 workers. Raw records: `cmra-quartet-build-v1/cia001-full-v1` (not tracked by Git). Full tables: `RESULTS_full-v1_analysis.txt`, produced by `analyze.py`.

## Integrity
- All searches completed. Competitive binaries reproduced the DIAG recorded moves 992/992.

## Measurement quality
- Referee final line bounded: 209/313 at 1M, 200/313 at 5M. The strict rule qualifies only 5-13 of 124 positions per cell, so the primary measure cannot rank engines.
- Everything below uses the secondary common-depth measure.
- The 1M and 5M referees share a top move on 75/124 positions.

## 5M referee, common depth, 124 positions (centipawns)
| Engine | Mean regret, 100K search | Mean regret, 1M search | 1M minus-S000 difference (positive favors arm), 95% bootstrap |
|---|---|---|---|
| S000 | 8.5 | 5.8 | baseline |
| CREDIT | 7.8 | 7.2 | -1.32 (-3.7, +1.0) |
| MIRROR | 7.4 | 4.8 | +1.08 (-0.9, +3.1) |
| REBOUND | 9.0 | 5.5 | +0.34 (-1.9, +2.6) |
| ANCHOR | 8.3 | 5.9 | -0.02 (-2.3, +2.3) |

No arm is distinguishable from S000. Intervals are unadjusted, per position, and there are many comparisons.

## By class, 1M search, 5M referee, mean regret
| Class (positions) | S000 | CREDIT | MIRROR | REBOUND | ANCHOR |
|---|---|---|---|---|---|
| persistent (78) | 6.7 | 7.7 | 5.4 | 6.3 | 6.1 |
| emerging (39) | 4.8 | 7.0 | 4.0 | 4.6 | 6.1 |
| unanimous reversal (7) | 1.7 | 1.6 | 1.6 | 1.6 | 1.6 |

On the 7 reversals, regret at 100K was 12.9 for every engine. Seven selected positions support no general claim.

## Expenditure
Reported nodes and mean depth are nearly equal across engines (about 100K / depth 15.3-15.5 and 1.0M / depth 21.2-21.3).

## Selection bias
The cohort was chosen from the four arms' instability, not S000's. S000 changed move between budgets on 54/124, the arms on 60-66; this difference must not be read as S000 being more stable.
