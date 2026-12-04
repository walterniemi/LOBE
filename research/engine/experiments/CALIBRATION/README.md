# LOBE–CALIBRATION | Adaptive residual intelligence

**Status: native source patch and isolated experiment tooling; native compilation, activation and competitive testing pending.** Implements RD-003 DISCOVERY-8 v2 §3.2, not a new Elo claim. Base infrastructure: QUINTET-RD 72df47c026020f4517554fb20204542b14410911. Stockfish development snapshot 96b1f64ec4b4bf725e6e5443fe99d14bac003f81, not a released SF20. Network nn-cffaa7088d7d.nnue; control bench 1473344.

## Frozen treatment
Per-worker 16,384 int16 entries (32 KiB), low bits of native side-aware pawn_key. Zero on Worker::clear (including new game), retained across successive go commands like histories. Existing correction-history eligibility plus depth >= 2: err=min(abs(bestValue-staticEval),1024); entry += (16*err-entry)/8, signed integer truncation; u=entry/16. No fitting, extra recursive probes, NNUE changes or modifications to correction-history updates. The integer fixed point can retain up to 7 scaled units; constant maximal error converges to 16377, not 16384. Applied margins: razoring -u/2, quiet futility +u/2, qsearch futility base +u/4. Existing futility bestValue bookkeeping and qsearch SEE threshold consume the modified value as specified; reverse futility, LMR, singular and other thresholds unchanged. No uncertainty term when OFF.

The correction update can reflect bounded selective values and capped decisive scores; the statistic is mean absolute residual magnitude, not calibrated variance or true game-theoretic error. Pawn-key collisions and coarse context may contaminate it. Counterfactual boundary crossings are local arithmetic events, not proof of actual additional searched moves or better decisions. Qsearch crossings count material futility only, not SEE boundary changes; no duplicate SEE call. COUNT adds per-worker counters, aggregated after worker completion and emitted before bestmove. Predicted bins compare pre-update u with the subsequent clipped error; they are descriptive and dependent. No extra table in COMP. Future aliasing analysis, alternative decay rates and context-key refinements require independent development evidence and a separate preregistered variant. Do not tune on the frozen screen.

## Build and audit (PowerShell)
From the existing checkout, use a new worktree; never switch an active tournament checkout.
```powershell
git fetch origin research/calibration
git worktree add --detach ../LOBE-CALIBRATION origin/research/calibration
cd ../LOBE-CALIBRATION
git submodule update --init -- research/engine/upstream/stockfish20-dev-20261130
$D = "research/engine/experiments/CALIBRATION"
$Source = "research/engine/upstream/stockfish20-dev-20261130"
$Build = "$HOME/chessprogram/LOBE-Arena/calibration-build-v1"
$Net = "C:/path/to/verified/nn-cffaa7088d7d.nnue"
$NetHash = Read-Host "Full trusted network SHA256 from verified QUINTET build manifest"
$env:Path = "C:\msys64\ucrt64\bin;C:\msys64\usr\bin;$env:Path"
py -3 -u "$D/build.py" --source "$Source" --net "$Net" --network-sha256 "$NetHash" --out "$Build" --make "C:\msys64\usr\bin\make.exe" --cxx g++ --arch native --jobs 8
$Diag = "C:/path/to/independent-diagnostic-positions.epd"
$Audit = "$Build/activation-audit.json"
py -3 -u "$D/activation_audit.py" --build "$Build" --positions "$Diag" --out "$Audit" --count 376 --workers 4
py -3 "$D/residual_report.py" "$Audit" --out "$Build/residual-report.json"
```
Ubuntu: use python3, make and g++ with the identical pin and network. Install python-chess for audit and arena. Output build directory must not exist. Four builds: CONTROL, CALIBRATION, CALIBRATION-OFF, CALIBRATION-COUNT. Require apply/reverse/reapply, perft4=197281, OFF/control bench=1473344, COMP/COUNT bench parity, and normalized fixed-node OFF/control and COUNT/COMP trace parity at 100K and 1M. Require actual margin consumption, updates and changed traces at both budgets. No productivity kill gate. Never race COUNT. Independent audit cohort, no tournament openings.

## Screen (separate execution authorization)
Use the common DISCOVERY-8 frozen opening block records 14001–14700 only if approved for this arm; shared block is deliberate across DISCOVERY arms, not a second independent sample. Exclusions must include earlier incompatible cohorts, never silently resample. Supply every required prior cohort and the approved block. The inherited arena supports nodes and fixed milliseconds per move, not true increment clocks.
```powershell
$Openings = "C:/path/to/arena-openings-v1.epd"
$Exclude = "C:/path/to/prior-cohort-exclusions.epd"
$Out = "$HOME/chessprogram/LOBE-Arena/calibration-stage1-v1"
$Common = @("--build",$Build,"--audit",$Audit,"--openings",$Openings,"--exclude",$Exclude,"--out",$Out,"--start","14001","--pairs","700","--nodes","100000","--workers","12")
py -3 -u "$D/arena.py" @Common
# Only after explicit run approval:
# py -3 -u "$D/arena.py" @Common --pilot --run
# py -3 -u "$D/arena.py" @Common --run
```
Repeat --exclude for all prior cohorts. One color-reversed pilot pair retained in the 1,400-game screen; report paired uncertainty, no tuning or winner selection during games. Follow RD-003/RD-002 promotion rules: mechanical failure or negative 95% upper bound archives; otherwise eligible for Stage 2, not proven stronger. Stage 2 fresh 500K–1M nodes, separate approval; Stage 3 true time controls on homogeneous dedicated hardware, not fixed-ms arena. Preserve negatives and freeze all provenance. No changes to existing QUINTET or DISCOVERY files; no tournament launched by this commit.

## Source receipts
Pinned source blob search.cpp: 13db56e991e7decfaba6fe9babba6b86a5d7dfc9; search.h: 2dd7049db0d7590bb353e978ff7535678a4ad934. Exact anchored edit locations and in-memory reverse reconstruction checked at patch generation. Full native compiler, git apply, executable hashes and runtime parity require the build gate above; no pass is presumed. The prior QUINTET runner and scoreboard are copied and adapted locally to avoid touching active runs.
