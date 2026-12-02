# FLOW Generation V — trajectory, continuous conflict and regulated effort

Four independent native search policies on original QREL-1 ordering. No original FLOW gate, no Gen IV modifications except ELASTIC deliberately uses PULSE's detector and changes magnitude. Full pinned NNUE, unrestricted SF19 opponent. All four hypotheses are exploratory and coefficients provisional, not fitted. No changes to previous branches.

- RESONANCE: recent four score differences in chronological order from existing iteration ring, compares late vs early absolute variation, detects reversal or expanding variation; at least 4 depths since best-move change. Late variation >=48, not less than half early variation, and reversal or increase required. Premium 4–10%. Settled steps rejected. Score differences in native units.
- EQUILIBRIUM: positive opposing conflict Q8 = 512*min(abs(h1),abs(h2))/(abs(h1)+abs(h2)+1), zero for matching signs. Require absolute combined magnitude >=768, weighted history 2*h1+h2<=-512, conflict>=64, relational score max(0,R)*(128+conflict)/256>=192. Parent-board pawn-safe, unpinned, SEE>=0. At most one actual restored LMR ply per node, no change to earlier pruning.
- ELASTIC: PULSE spread >=64, depth>=8 and best-move stable>=3, original 4–12% premium multiplied by depth scale clamp(depth-6,2,8)/8 and reserve scale clamp((clock/ordinary_optimum-4)/16,0,1). Never above PULSE magnitude.
- ENTROPY: uses positive main-history weights of normal noncapture legal root moves. Normalized Gini-Simpson diversity D=n/(n-1)*(1-sum(w_i^2)/sum(w_i)^2), monotonic in Renyi-2 entropy for fixed n. It is not Shannon entropy or a calibrated move probability. Require >=3 positively weighted candidates, total mass >=1024, depth>=8, best move stable>=3. Premium ramps from 0 at D=.65 to 8% at D=.95. Does not force MultiPV or enumerate new moves.

Three time policies modify only existing soft budget under ordinary timed single-PV non-ponder searches; no depth/node/movetime/mate/infinite/nodestime limits. Existing hard time maximum, mate stops and legality unchanged. EQUILIBRIUM modifies search depth only after ordinary pruning. No telemetry in competitive binaries, no D30 or training; intervention-specific effect is not identified by win/loss alone. Separate instrumented on/off diagnostics still needed.

## Tournament

20 fresh shared roots, both colors, 40 games per candidate, 160 games total. Four per-candidate competitive slots and four supplementary FIFO reviews. Existing 10+0.1, 1 thread, 32 MiB hash. Prior frozen cohorts including Gen IV excluded even if incomplete. Automatic review checkpoint on final game or STOP. Native build and resource probe use separate directories; no concurrent tournament or automatic launch.

```powershell
cd C:\Users\walte\chessprogram\LOBE-OCTET
git fetch origin refs/heads/research/flow-generation-5:refs/remotes/origin/research/flow-generation-5
git worktree add --detach ../LOBE-FLOW-V origin/research/flow-generation-5
cd ../LOBE-FLOW-V
py -3 -u engines/quantum/generation5/check_patches.py
py -3 -m unittest discover -s engines/quantum/generation5 -p "test_generation5.py"
# Only after current tournament releases shared lock:
py -3 -u engines/quantum/generation5/build_generation5.py --build
$gameCPUs = "0,1,2,3"
$reviewCPUs = "4,5,6,7"
py -3 -u engines/quantum/generation5/probe_resources.py --game-cpus $gameCPUs --review-cpus $reviewCPUs --run
py -3 -u engines/quantum/generation5/run_generation5.py --game-cpus $gameCPUs --review-cpus $reviewCPUs --run --batch-seconds 3600
```

Use previously verified CPU masks, not necessarily the illustrative ones. Resume using same command and commit. STOP path: LOBE-Arena/flow-generation5-study-v1/STOP. Remove both STOP files only when intentionally resuming a stopped batch. Full native build, Windows tests, probe and matches pending.

## Validation completed

All four native patch hunk counts, old context/removal lines and embedded header identity checked against the exact pinned source. Standalone arithmetic suite compiled and executed with GCC 14.2.0, -std=c++17 -O2 -Wall -Wextra -Werror. Initial test expected a premium for a decaying oscillation (late variation 60 vs early 130); corrected the test to require no premium and added a sustained oscillation test. No policy coefficients changed. Tested Git blob IDs: header 25729d41395567db70f927907c0dbc127a14db31, test 10a701854ca0daadb5869f6b7c74f52fa5c7db4b. Full native compilation and runtime verification remain pending.
