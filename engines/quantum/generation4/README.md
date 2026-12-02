# FLOW Generation IV — convergence and disagreement

Four fresh search policies based on QREL-1 ordering, **without the original FLOW gate** except the new COMMITTEE one-ply relief. Same full network and pinned Stockfish 19. Separate exploratory cohort, 40 games per candidate, 160 total. One active slot per candidate, four parallel supplementary reviews. No training, no claim of a calibrated oracle.

- REFLEX: multiply ordinary soft time budget by 0.92 only at depth >=10, best move stable >=5 iterations, range of current and four recent completed scores <=16 native units. Existing time policy already accounts for move stability; this is a small additional score-stability hypothesis. Not a correctness certificate.
- PULSE: soft time premium 4–12%, when depth >=8, best move stable >=3 iterations and five-score range >=64. Existing hard maximum unchanged. This tests quiet-looking but volatile decisions. Both time policies use single PV, no strength handicap, no ponder, no inexact/decisive scores. They do not modify fixed-node/depth searches.
- RECHECK: after at least two fail-high retries at root depth >=8 with changed PV, subtract one less ply from retry reduction. Still uses existing aspiration expansion and hard stops; no separate search. Only single PV without handicap.
- COMMITTEE: main history and immediate continuation history disagree in sign and strength, weighted history remains negative, QREL relational gain >=192, pawn-safe, unpinned, SEE>=0. One existing LMR ply restored at most per node. These history signals are not independent predictors; no network committee in live search.

All provisional coefficients frozen before testing. No D30 searches or intervention telemetry in competitive runs. ORACLE requires qualified teacher data; COUNTERFACTUAL is a diagnostic protocol, not a competitive engine. Neither is advertised as trained or implemented. Results from AXIOM's small-network control cannot be compared directly to full-network SF19.

## Windows
```powershell
cd C:\Users\walte\chessprogram\LOBE-OCTET
git fetch origin refs/heads/research/flow-generation-4:refs/remotes/origin/research/flow-generation-4
git worktree add --detach ../LOBE-FLOW-IV origin/research/flow-generation-4
cd ../LOBE-FLOW-IV
py -3 -u engines/quantum/generation4/check_patches.py
py -3 -m unittest discover -s engines/quantum/generation4 -p "test_generation4.py"
py -3 -u engines/quantum/generation4/build_generation4.py
# Only after previous tournament has stopped and released global lock:
py -3 -u engines/quantum/generation4/build_generation4.py --build
$gameCPUs = "0,1,2,3"
$reviewCPUs = "4,5,6,7"
py -3 -u engines/quantum/generation4/probe_resources.py --game-cpus $gameCPUs --review-cpus $reviewCPUs --run
py -3 -u engines/quantum/generation4/run_generation4.py --game-cpus $gameCPUs --review-cpus $reviewCPUs
py -3 -u engines/quantum/generation4/run_generation4.py --game-cpus $gameCPUs --review-cpus $reviewCPUs --run --batch-seconds 1800
```
Use previous verified CPU masks. Repeat batch command if needed. STOP at LOBE-Arena/flow-generation4-study-v1/STOP; active games finish, reviews checkpoint. Prior Gen III plans (even incomplete) excluded, along with earlier recorded cohorts. No concurrent competitive experiments or automatic next tournament. Distinct build/output directories. Local native compilation, policy tests, scheduler tests, probe and competitive execution are pending.
