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

## Experiment plan (not executable yet)

Fresh shared 20 roots, color reversed, 40 games per descendant exclusively against SF19. Optional 40 QREL-1 matched lineage-control games (200 total), subject to approval. 4 simultaneous games plus 4 independently queued LobbyChess D15/D20 analysis workers in future runner, no waiting on color pairs, explicit resource isolation. No legacy runner reused for this study. Need implement individual-game durable acceptance, scheduling, separate analysis lock/CPU policy, and archive compatibility before playing. Review current Generation I evidence and use same-root candidate-constrained D30 where justified; do not tune on held-out openings.

Phase, memory, sparse cubic interactions, incremental cache and counterfactual training are later ablations, not bundled into these four candidates. GEOMETRY and COHERENCE are compound hypotheses; subsequent ablations needed to attribute improvement to specific features. FUSION does not establish synergy without matched QWINDOW control. Standalone C++17 kernel tests passed with GCC 14.2.0, -O2 -Wall -Wextra -Werror, using byte-identical Git blobs 7a4d0979bc021ff4370fd57ac66de781d805bf1a (header) and 189611f09a72f75602ffcb98602e49d5a5862701 (test). All four patch hunk counts and upstream contexts were independently checked against the pinned source. Native Stockfish compilation, git apply --check on the local upstream worktree, UCI smoke/perft and competitive matches remain unrun.
