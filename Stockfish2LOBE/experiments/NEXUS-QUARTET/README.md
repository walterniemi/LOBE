# NEXUS-QUARTET — four isolated experiments

> **Build integrity correction (2026-12-03):** the original RAE 278-game run used pristine source in all arms. Exit-code-only patch checking could silently skip changes. This branch now initializes each build as a separate Git root, verifies every intended source target changed, reverses and reapplies byte-for-byte, and records source hashes after compilation. Use a new output directory; do not reuse the old build or tournament receipts. The separate FUSION parity/activation gates remain mandatory; direct bench differentiation is recorded for the other arms.

Baseline: pristine S000 99cbdc174bba11581872255d325dc29d6fdb663b; same pinned NNUE as RAE-QUARTET. No inherited RAE or SCP interventions. All arms use single-thread native MultiPV1 in competition. Experimental thresholds frozen for this generation; no strength claim.

| Arm | Single intervention |
| --- | --- |
| CONTROL | Unmodified S000 |
| LOBE-09-RESERVE | Two extra candidate slots before native quiet skip when TT move is capture, depth >=4, not in check. Existing pruning and cutoffs remain; not a guarantee of two extra searched quiet moves. |
| LOBE-10-CONTEXT | Quiet move ordering transfers one coefficient from main history to immediate continuation history; all other terms unchanged. |
| LOBE-11-DISSENT | Non-PV normal noncapture nonchecking late move, general history <0, recent two continuation histories sum >=2048, and native weighted statScore <=0, guarded; cancel one existing LMR ply only when 2<=d<newDepth. Reuse existing three history reads and preserve native statScore arithmetic, re-search and pruning. |
| LOBE-12-FUSION | S017 T2S shared two-transition tile-major accumulator path only. Exact intermediate checkpoints and native fallback. No RFC/profile code, no weight or search policy changes. Fixed-width SIMD required. |

FUSION source port is taken from 8d77a19af1059d13dde59bd2d8c4906acda58697, S017 implementation. Compile with LOBE_FLA_T=1; a separate VERIFY build checks every fused lane and PSQT checkpoint, then D13 and N100K native bench signatures must match CONTROL for both FUSION binaries (timing/hashfull omitted). A positive verification activation count is required. Verification binary is never a competitive arm. These gates do not prove universal parity. All five competitive builds and verifier must pass perft4 split equivalence. Native builds and arena play are not performed remotely by this commit.

## Windows PowerShell
From LOBE root:
```powershell
$arena = "$HOME\chessprogram\LOBE-Arena"
$build = "$arena\nexus-quartet-build"
$net = "$arena\m448-ablation-build\Stockfish19\stockfish\src\nn-1a298aa575a0.nnue"
$env:Path = "C:\msys64\ucrt64\bin;C:\msys64\usr\bin;$env:Path"
py -3 -u .\Stockfish2LOBE\experiments\NEXUS-QUARTET\build.py --net "$net" --out "$build" --make "C:\msys64\usr\bin\make.exe" --arch native --jobs 8
```
New external output directory required; set net to actual pinned file if needed. Build manifest schema nexus-quartet-build-v1. Use dedicated NEXUS Arena runner, separate opening cohort and output directories from RAE/SCP. No tuning based on pilot. 40 reversed-color pairs per arm at 100K nodes and 200ms each; six parallel games, hash 32MB, threads 1, common openings per mode. FUSION fixed-node is a parity control, not an Elo improvement hypothesis. Equal-time is the horsepower experiment. Archive PGNs, move-level telemetry, manifests and results. Candidate-level search allocation requires separate instrumentation.

### DISSENT admission refinement (before native competition)
Native Step 18 already decreases LMR for positive statScore. DISSENT now requires strictly negative general history and nonpositive aggregate native statScore, so its relief is reserved for positive recent context that remains masked by the weighted native aggregate. No additional history reads, no new threshold calibration, no other arm changed. This may reduce activation; direct benchmark differentiation remains required for competitive admission. Native compilation and measured activation remain pending.
