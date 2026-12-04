# CIA-001: root decision counterfactuals

Status: full cohort run completed (`full-v1`). See [RESULTS.md](RESULTS.md).

## Question
On positions where search decisions are unstable across a tenfold node increase, how do the moves chosen by pristine Stockfish and the four CMRA arms compare under a deeper forced-candidate referee?

## Cohort (discovery only)
Derived from the CMRA activation audit (500 positions, 100K and 1M nodes, four DIAG binaries).

| Class | Positions |
|---|---|
| persistent_disagreement | 78 |
| emerging_disagreement | 39 |
| unanimous_reversal | 7 |

These 124 positions were selected after observing results. They must not be reused as confirmation data. "Unanimous" refers to the four arms only; CONTROL was not part of the audit.

## Protocol
1. S000 (CMRA build CONTROL) and the four competitive CMRA binaries search each position at 100K and 1M nodes.
2. Every distinct move is searched alone (`searchmoves`) at 1M and 5M nodes by S000, in the same output directory.
3. One thread, 32 MB hash, 12 workers by default. Engines persist per worker; `ucinewgame` and `Clear Hash` precede every search.
4. Each record keeps requested nodes (no depth is requested), reported depth, seldepth, nodes and time, cp or mate, bound type and PV for the final and last unbounded line, plus unbounded scores by depth.

## Regret (defined before the full run)
- **Primary, strict:** all candidates end with unbounded cp scores, and the candidate and best share a final depth. Otherwise unqualified.
- **Secondary, common depth:** unbounded cp of every candidate at the deepest depth they all reported. Uses partial searches, so it is weaker evidence.
- The 5M referee is the main reading; 1M shows stability. Report qualified counts with every mean.

## Smoke results (2 positions, `cia001-smoke-v2`, `cia001-calibration-v1`)
- Interrupt after 7 searches, torn final line, resume: completed (first smoke directory, earlier harness revision).
- Persistent-reset versus fresh process: 20/20 identical in move, depth, seldepth, nodes, score, bound and PV.
- Competitive versus DIAG recorded moves: 16/16 identical.
- Referee final line bounded in 3/8 searches, all at 1M.
- 12-worker S000 throughput, including engine startup: 3.18M nps (100K), 3.81M (1M), 4.09M (5M).
- Two positions say nothing about decision quality.

## Limits
- The referee is the same engine family as the arms. Its preference is not ground truth.
- Arms are the four CMRA engines. The frozen confirmation candidates are not searched here.
- Wall time and NPS under 12 workers include contention. Compare expenditure by reported nodes.
- This measures root decisions only. It does not attribute a decision to any individual intervention (CIA-002) or measure computational return (CIA-003).

## Frozen confirmation candidates
`confirmation-freeze.json` records binary, patch, manifest and network hashes. Copies of the original binaries are in `chessprogram/LOBE-Arena/frozen-confirmation-v1`. DEFER is the verified RAE build v4.

## Use (from the repository root)
```powershell
$D = "Stockfish2LOBE/experiments/CIA-001"
$B = "cmra-quartet-build-v1"
py -3 "$D/cia001.py" plan --cohort "$D/cohort-124.json"
# full cohort; repeat the identical command to resume; create a STOP file in the output directory to pause
py -3 -u "$D/cia001.py" run --cohort "$D/cohort-124.json" --build "$B" --out "$B/cia001-full-v1" --workers 12 --run
```
If a killed process leaves a `RUNNING` file, confirm no run is active, then delete it.
