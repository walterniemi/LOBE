# FLOW Generation III — four independent search-allocation experiments

No modifications to QREL-1 ordering or existing pruning. All candidates derive from exact QREL-FLOW native patch. They change one intervention gate each; at most one real ply per node, only ordinary late nonchecking quiet knights at eligible nonroot nodes. No new independent searches. No intervention telemetry in competitive binaries; separate diagnostic instrumentation remains future work.

- ADAPTIVE: depth- and move-ordinal-dependent thresholds; lower shallow threshold 160 and higher thresholds up to 448. History threshold moves between -896 and -1536. Not a calibrated adaptive estimator.
- GUARDIAN: original threshold, skip pinned knight and require nonnegative SEE before depth relief. A conservative tactical proxy, not proof of safety.
- BUDGET: original trigger plus cost proxy threshold 192 + 32*clamp(reducedDepth-2,0,12); no actual node prediction or token accounting.
- PHASE: weighted material units (minor=1, rook=2, queen=4, both colors), threshold 128+8*clamp(material,0,24). Lower in low-material positions, higher in material-rich positions. No guarantee of endgame improvement.

Frozen provisional coefficients; no tuning on confirmation evidence. Four new variants, 20 new shared roots, both colors, 160 total games, Stockfish 19 exclusively. Exclude all frozen earlier roots including stopped confirmation. One active game slot per candidate (four total while all have games left) and four supplementary reviewers. Live starts/outcomes/standings, no per-position spam. Stop reviews at final competitive acceptance or root STOP; also stop admitting review backlog after fatal game failure once remaining games finish. All four candidates and clean stock built in isolated new worktrees, no previous binaries overwritten. New resource probe required for new baseline binary and masks.

Windows PowerShell, from a sibling LOBE checkout:
```powershell
cd C:\Users\walte\chessprogram\LOBE-OCTET
git fetch origin refs/heads/research/flow-generation-3:refs/remotes/origin/research/flow-generation-3
git worktree add --detach ../LOBE-FLOW-III origin/research/flow-generation-3
cd ../LOBE-FLOW-III
py -3 -u engines/quantum/generation3/check_patches.py
py -3 -m unittest discover -s engines/quantum/generation3 -p "test_generation3.py"
py -3 -u engines/quantum/generation3/build_generation3.py
# Only after prior study fully stopped:
py -3 -u engines/quantum/generation3/build_generation3.py --build
$gameCPUs = "0,1,2,3"
$reviewCPUs = "4,5,6,7"
py -3 -u engines/quantum/generation3/probe_resources.py --game-cpus $gameCPUs --review-cpus $reviewCPUs --run
py -3 -u engines/quantum/generation3/run_generation3.py --game-cpus $gameCPUs --review-cpus $reviewCPUs
py -3 -u engines/quantum/generation3/run_generation3.py --game-cpus $gameCPUs --review-cpus $reviewCPUs --run --batch-seconds 1800
```
Use previous successful masks, not blindly the illustrative defaults. New output flow-generation3-study-v1. STOP at study root prevents admissions and creates reviews/STOP to checkpoint reviewers. Remove both STOP files only after previous process exits and only if resuming intentionally. Soft deadline, in-flight work finishes. No automated D30 or next tournament. Standalone arithmetic regression suite actually compiled and executed with Debian GCC 14.2.0, -std=c++17 -O2 -Wall -Wextra -Werror. Git blob identities matched committed header 1f7849aaf3f2a253f49fdeac46c0090b5d23d1e9 and test d8cf34ecdec2bfa225e1d2b7ad4aa58563b2b903. All four patch context lines compared against pinned upstream, embedded policy headers identical. Full git apply, native build, Windows scheduler tests, probe and games not yet executed; verify locally. This branch is a screen, not confirmation.
