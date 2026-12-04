# NEXUS Gen2 — independent descendants

Pinned pristine S000: 99cbdc174bba11581872255d325dc29d6fdb663b. Same network, controls, arm names and native build flags as Gen1; Gen2 directory and manifest distinguish the generation. Gen1 branch and binaries are unchanged.

## Pre-test hypotheses

| Arm | Gen1 Elo / NPS | Gen2 isolated change |
|---|---|---|
| 09 RESERVE | +13.03 / -0.91% | Same TT-capture/depth/check gate; reserve 1 when improving and 3 when not improving, rather than fixed 2. |
| 10 CONTEXT | -26.11 / -1.34% | Restore native coefficients; only when general history is negative and both immediate histories positive, add (recent0-general)/4, a conditional quarter-weight transfer. |
| 11 DISSENT | +26.11 / -1.29% | Retain Gen1 eligibility; relief 512..1024 reduction units, increasing with recent-history sum. Restore at most one ply only when the native integer reduction boundary is crossed; no extension or other r changes. |
| 12 FUSION | 0 / -2.81% | Keep verified two-transition kernel; attempt only if sum of the two raw dirty-threat list sizes is <=24; otherwise native sequential fallback. Raw list size is a workload proxy, not extracted feature count. |

These thresholds are prospectively chosen engineering hypotheses, not fitted optima. Positive Gen1 Elo estimates were inconclusive; FUSION must maintain exact search parity. No changes to evaluation or training data. No integration of multiple arms.

## Execution
From repository root, use build.py with the same pinned NNUE and fresh output directory nexus-gen2-build-v1. Arena adapter uses exact original root run_nexus_v2.py (SHA-256 pinned in adapter), retaining live leaderboard, node telemetry, legal PGN replay, resumable pilot, and STOP. It uses a fresh cohort file and excludes prior Arena plan openings. Run --self-test before --run --pilot; then --run with identical options. Do not use --allow-identical unless deliberately admitting an unresolved activation result.

Builder requires isolated roundtrip patch evidence, identical perft splits, direct fixed-node traces for search arms, FUSION D13/N100K parity and positive lane verification. Native compilation and performance testing are not yet performed. Search differentiation is not a direct intervention count; counters for search-arm activation remain future diagnostic work. FUSION speed should be measured separately with repeated randomized same-core runs before equal-time race.

## Interpretation
Run Gen2 vs pristine S000 on held-out paired openings at equal nodes, then equal movetime. A fresh-cohort estimate versus S000 is not direct proof of Gen2 superiority over Gen1. A direct Gen1-vs-Gen2 paired confirmation is needed for claims of improvement. Do not sum Elo gains across independently selected arms.
