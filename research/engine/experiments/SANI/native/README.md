# SANI native R8 — first compiled research kernel

Not a Stockfish build or a trained chess engine. No changes to native Stockfish,
Magnitude, NNUE, pruning, reductions or production. This is an isolated
C++17 arithmetic prototype derived from the Python ISA/POL-SHARED feature layout.

## Run

From the repository root in PowerShell with a C++17 g++ toolchain:

    $D = "research/engine/experiments/SANI/native"
    g++ -std=c++17 -O3 -Wall -Wextra -Werror "$D/bench.cpp" -o "$env:TEMP/sani-r8-bench.exe"
    if ($LASTEXITCODE -ne 0) { throw "Compilation failed" }
    1..3 | ForEach-Object { & "$env:TEMP/sani-r8-bench.exe"; if ($LASTEXITCODE -ne 0) { throw "Benchmark failed" } }

Linux: g++ -std=c++17 -O3 -Wall -Wextra -Werror bench.cpp -o bench && ./bench
Optional separate sanitizer run: -O1 -g -fsanitize=address,undefined.
Do not compare sanitizer timing with release timing.

## Arithmetic contract

Rank 8, 768 absolute piece-square rows, int8 embeddings, signed int16
ISA readout, int64 projections/corrections; active occurrences <=32.
The kernel receives validated deltas (<=4 removes and <=4 adds).
Validate layout against actual legal position transitions before entry.
No unchecked caller can claim safety: update/apply/features assume valid
IDs and consistent state, and model.prepare() must be called first.
All model bounds are conservative for this fixed domain. No floating
point inference. Readout coefficients are int16 in a common denominator,
bias in denominator-scaled native ordering points, ties-to-even rounding,
residual cap frozen. Features must have absolute magnitude <=10M. A 40-term
sum plus the bounded bias fits int64. No neural evaluation or pruning bounds.

POL feature vector: dz[8], z*dz[8], dz^2[8], pair_delta[8], flags[8].
Flags in exact Python order: mover type, captured piece value, promotion
value, capture, gives check, castling, root in check, mover white.
Caller supplies flags and validates legal root candidates. Candidate
wrapper rejects duplicate IDs, preserves stages, protects singleton
priorities assigned by caller, falls back entire stage on readout failure.
Disabled/exact boundary skips residual; wrapper sorting is not proof of
bit-identical native search. Actual disabled native hook must bypass all
extra work and preserve Stockfish's original order.

Bench checks 1,000 synthetic signed transitions and reversals, direct
pairwise deltas, multi-piece layouts, signed extremes, invalid IDs and
stage/fallback behavior. Times precomputed delta update+score+undo,
full pair score, and feature/readout alone. No legal-board extraction,
model loading, root setup, native move-picker, actual cache misses or
energy measured. Synthetic model parameters only. Correction table costs
6144 bytes in addition to state and embeddings; scalar state alone is 72
bytes vs dual 128 bytes on this x86-64 implementation. Do not extrapolate
kernel timing to NPS, equal-time strength or mobile performance.

## Competitive integration gates

1. Native root telemetry: exact root history, legal moves, original
   native ordering score/stage, first visit nodes, leader changes,
   reduced/full re-searches, and actual costs. Collect separately for
   frozen SF19, M384 and M448; no changes to their binaries here.
2. Train only from independently qualified sibling preferences with
   disjoint root/game/opening lineages. Measure ordinary versus
   consequence-weighted rank learning at the same rank and cost. Need
   actual native ordering errors, not merely inferior alternatives.
   Current tiny corpus is for pipeline screening, not strength training.
3. Freeze embedding/readout/schema/cap and native-unit conversion.
   Export and compare integer arithmetic against Python oracle including
   full model bytes, no truncation or clipping of parameters, and actual
   consequential rank errors. Existing Python POL normalization is not
   automatically native ordering points.
4. Actual native integration initially root-only; legal move-picker deltas,
   protected stages, all baseline operations and exact boundaries retained.
   Bypass when disabled; zero residual parity at fixed nodes. Do not add
   separate full-board attack graph in the hot path.
5. Compare SF19, M384, SF19+POL-R8, M384+POL-R8. Keep M448 as additional
   competitor rather than declaring its coefficient superior. First
   fixed 100K, then 10+0.1s, then 60+0.6s, fresh paired openings, identical
   resource limits. Measure recovery nodes, NPS, complete feature costs,
   equal-time strength. No engine games started by this prototype.
