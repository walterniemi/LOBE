# QREL Generation II

Four independent native descendants of QREL-1, plus unchanged QREL-1 lineage control. No external engine implementations. Stockfish pinned to edb0d9db6731067ec50ce619ff372b463bc4dd5d; same full NNUE as QUANTUM I. Coefficients are proposed frozen ordering units, not fitted cp. No engine runs, training or strength claims in this commit.

| Candidate | Mechanism | Scope |
|---|---|---|
| GEOMETRY | Piece-specific bounded threat/support/risk interactions, with occupancy-adjusted slider attacks | Normal quiet pawns, bishops, rooks; original knight code unchanged |
| COHERENCE | Difference in knight/bishop attacks on shared enemy R/Q/K, risk cancellation of positive combined score using parent pin/SEE | Normal quiet knights only |
| FLOW | Relational delta >=192, 2*mainHistory+contHistory0 <=-1024, destination not enemy-pawn-attacked; nonroot late quiet knight depth>=4, no check or TT move | One real ply of existing LMR relief per node maximum |
| FUSION | Unmodified QREL-1 + unmodified QWINDOW-1 | Quiet knight ordering + initial root aspiration |

GEOMETRY uses parent pawn support and lesser-threat maps, not full child attack maps; it is a bounded proxy. COHERENCE correction capped ±512, so very large original positive deltas may retain some credit after risk cancellation. FLOW uses a cheap history-score proxy instead of ranking all moves; it cannot recover moves discarded by earlier pruning. Existing pruning, NNUE, TT, capture ordering, time controls and native verification remain intact. No independent extension introduced.

## Preflight / build (Windows UCRT64)

From separate Generation II worktree:
```powershell
py -3 -u engines/quantum/generation2/check_patches.py
py -3 -u engines/quantum/generation2/build_generation2.py
# Only after existing LobbyChess review batch is stopped/completed:
py -3 -u engines/quantum/generation2/build_generation2.py --build
```
Standalone kernel test (C++17 compiler): `g++ -std=c++17 -O2 -Wall -Wextra -Werror test_policy.cpp -o test_policy` then run test_policy from this directory. The test header is the same text added to the three patches; verify identity when changing it. Build includes clean SF19 + five variants, in distinct worktrees in sibling Arena/qrel-generation2-build, with same perft/UCI smoke gates as Generation I. Do not run concurrent builds/reviews.

## Integrated experiment pipeline (implemented; Windows validation pending)

Four new descendants x40 games, 160 total against stock SF19 only. Optional --include-control schedules 40 QREL-1 games (200 total); not enabled by default. 20 shared fresh roots, both colors, independent durable PGNs. Four simultaneous Fastchess jobs, each with one game; four separate spawned analysis processes consume accepted games in acceptance-time order. Reviews are copied exactly from LOBE review commit 9abf22f, with D15 MultiPV2, D20 Great check, 16 MiB hash, original master book and FEN-adapted human-calibrated Game Rating V3. All settings frozen; no changes to earlier branches.

Windows single CPU group only. Choose four or more distinct logical CPUs per pool, preferably on different physical cores; below example masks are illustrative, not a hardware recommendation. Game manager and its child engines inherit game affinity; reviewers inherit review affinity. No guarantee of thermal/cache/physical isolation. Probe measures short fixed-node isolated vs concurrent stock throughput; 90% threshold is an initial engineering gate, not a validated scientific threshold. Explicit --accept-contention required below it; never silently reduce workers.

After native build validation and with no other workloads running:
```powershell
py -3 -m unittest discover -s engines/quantum/generation2 -p "test_generation2.py"
py -3 -u engines/quantum/generation2/probe_resources.py --game-cpus 0,1,2,3 --review-cpus 4,5,6,7 --run
py -3 -u engines/quantum/generation2/run_generation2.py --game-cpus 0,1,2,3 --review-cpus 4,5,6,7
py -3 -u engines/quantum/generation2/run_generation2.py --game-cpus 0,1,2,3 --review-cpus 4,5,6,7 --run --batch-seconds 240
```
Replace CPU lists according to actual hardware. Same frozen flags and probe report on resume. STOP at study root prevents new admissions; existing games finish and review searches are checkpointed at the batch deadline. STOP under reviews stops review work only. No automatic retries of failed games; inspect logs and explicitly --retry-failed-games. --review-only --run drains accepted games without competitive play, even if tournament incomplete (failed game attempts still require inspection). Soft 240-second admission cutoff, not a hard wall clock limit; in-flight games and positions, report and ZIP writes can extend it. All raw receipts are revalidated on resume. Check local Fastchess version's single-game color behavior with first real batch; mismatches fail closed, not scored.

Output sibling Arena/qrel-generation2-study-v1: plan, games, review evidence, summary.json, combined.json, cumulative ZIP. Bootstrap uses complete reversed-color pairs, comparative scores only on common complete roots. The raw-line reservoir sampler is a deliberate new cohort selection method (duplicates in book have greater weight), excludes historical roots including frozen Gen I and prior Gen II plans, avoids millions of board constructions. It is not a uniform unique-root sample.

Export D30 candidates without running any engine:
```powershell
py -3 -u engines/quantum/generation2/export_d30.py --out ../LOBE-Arena/qrel2-d30-candidates.jsonl
```
These are D15-screened actual moves vs D15 preferred alternatives, with full replay history, legal UCI candidates and provenance. Not a matched stock move counterfactual until separate matched candidate generation; not causal feature attribution. Existing F004 can grade the exported positions using explicit --candidate arguments and verified stock binary hash. No automatic D30.


Phase, memory, sparse cubic interactions, incremental cache and counterfactual training are later ablations, not bundled into these four candidates. GEOMETRY and COHERENCE are compound hypotheses; subsequent ablations needed to attribute improvement to specific features. FUSION does not establish synergy without matched QWINDOW control. Standalone C++17 kernel tests passed with GCC 14.2.0, -O2 -Wall -Wextra -Werror, using byte-identical Git blobs 7a4d0979bc021ff4370fd57ac66de781d805bf1a (header) and 189611f09a72f75602ffcb98602e49d5a5862701 (test). All four patch hunk counts and upstream contexts were independently checked against the pinned source. Native Stockfish compilation, git apply --check on the local upstream worktree, UCI smoke/perft and competitive matches remain unrun.
