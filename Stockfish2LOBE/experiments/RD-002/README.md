# RD-002 — enhanced DISSENT, DEFER and ANCHOR models

Plan, gates and amendments: `Stockfish2LOBE/evidence/RD-002-enhancement-plan.md`.

**Status:** Step A (builds and identity gates). No games and no strength claim. All files are uncommitted. Provenance is the SHA-256 of every input, recorded by `build.py`, plus a byte copy of each input in the build output.

## Models

Each model is "frozen parent + one change". The `PARENT` build mode compiles the change out and must reproduce the frozen parent bit-for-bit on the bench signature.

| Directory | Parent (frozen patch sha256) | The one change |
|---|---|---|
| `DISSENT-G3P` | NEXUS-QUARTET LOBE-11-DISSENT (`8c1a28c5…`) | The child's hindsight sees the native reduction, so the relief is exactly +1 ply |
| `DISSENT-G3X` | NEXUS-GEN2 LOBE-11-DISSENT (`4385c369…`) | G2's graded relief is also applied to the Step 15 pruning-depth estimate |
| `DEFER-G2I` | RAE-QUARTET LOBE-02-DEFER (`bce8d827…`) | Every per-move consumer of moveCount uses the native-order ordinal (ordering-only) |
| `ANCHOR-G2P` | CMRA-QUARTET LOBE-16-ANCHOR (`68f699a3…`) | Pure dose; exact +1 ply only where native depth ≥ 2 (Amendment A1) |

Each `engine.patch` is one unified diff against pristine S000 (`99cbdc17…`). It contains the parent's changes, the RD-002 change, the shared header `lobe_rd2.h`, and only for ANCHOR the parent's `lobe_cmra.h`.

## Compile modes (`EXTRACXXFLAGS`)

| Mode | Flags | Meaning |
|---|---|---|
| COMP | — | Competitive enhanced model |
| OFF | `-DLOBE_RD2_OFF` | Mechanism compiled out. Must equal S000. |
| DIAG | `-DLOBE_RD2_DIAG` | Counters printed on stderr as `RD2 k=v …` before `bestmove`. Search unchanged. |
| PARENT | `-DLOBE_RD2_PARENT` | Reproduces the frozen parent |
| PARENT-DIAG | `-DLOBE_RD2_PARENT -DLOBE_RD2_DIAG` | Parent with counters. Measures, for example, G1's delivered dose. |
| ADMIT | `-DLOBE_RD2_ADMIT` | Randomized admission among predicate events. `LOBE_RD2_P` in 1/65536, default 32768. |
| PLACEBO | `-DLOBE_RD2_PLACEBO` | Random guard-population events at `LOBE_RD2_RATE` (required), then randomized admission. G3X also needs `LOBE_RD2_RELIEF`. |

**Coin.** The coin is `splitmix64(key ^ move·φ ^ ply<<56 ^ seed) & 0xFFFF`. It has no RNG state and no dependence on node count or time.

**Units randomized:**
- DEFER-G2I: the node. Treated nodes defer; withheld nodes only detect.
- DISSENT-G3X: only the pruning relief (Amendment A2).
- Otherwise: the event.

## Files

| File | Purpose |
|---|---|
| `lobe_rd2.h` | Modes, coin, counters, report; the hindsight/dose arithmetic and the G2 relief and boundary helpers |
| `test_rd2.cpp` | Header tests, run in all 7 modes. They include an exhaustive check (> 1M cases) that G2's boundary rule equals `r -= relief`, and the depth-1 dose exception. |
| `build.py` | Step A: 29 builds (CONTROL + 4 models × 7 modes), perft, zero-warning gate, bench identity gates, counter gates |

## Run (PowerShell; the Bash tool's TEMP breaks gcc's LTO temp files)

```powershell
$env:Path = "C:\msys64\ucrt64\bin;C:\msys64\usr\bin;$env:Path"
$A = "C:\Users\walte\chessprogram\LOBE-Arena"
py -3 -I -B -u Stockfish2LOBE/experiments/RD-002/build.py --net "$A\nn-1a298aa575a0.nnue" `
   --b1 "$A\rd001-tests\B1-bench" --out "$A\rd002-build-v1" `
   --make C:\msys64\usr\bin\make.exe --cxx C:\msys64\ucrt64\bin\g++.exe --arch native --jobs 8
```

Use a new `--out` for each run. The builder refuses to start while other Stockfish processes run.
