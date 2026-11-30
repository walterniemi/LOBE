# E020 — QIMO interaction ablation

Status: header arithmetic tested; six alternative source patches prepared against official SF19 edb0d9db6731067ec50ce619ff372b463bc4dd5d. Full engine build, perft, comparative searches and Elo are pending. No modification to the upstream gitlink or app.

## Hypothesis

A sparse interaction between two binary quiet-pawn features can improve short-budget search beyond standalone weights or a larger additive bonus. E010 motivates this question; it has not established Elo. This is a classical scoring model, not quantum computing.

| Variant | Promotion | Attack | Interaction | Both |
| --- | ---: | ---: | ---: | ---: |
| A (unmodified) | 0 | 0 | 0 | 0 |
| B | 256 | 0 | 0 | 256 |
| C | 0 | 256 | 0 | 256 |
| D | 256 | 256 | 0 | 512 |
| E | 256 | 256 | 256 | 768 |
| F | 384 | 384 | 0 | 768 |
| G | 256 | 256 | -256 | 256 |

Weights are internal ordering points. F matches E on both-feature moves but differs on single-feature moves; include all feature strata. G suppresses the additional combined bonus, not the entire move score. Feature predicates are exactly E010's: normal quiet pawn push, passed pawn arriving on the relative seventh rank, and pawn attack on an enemy rook or queen from the destination. No changes to NNUE, TT, reductions or captures. Baseline A is untouched upstream, not a patched zero-weight build. D/E are intended to be behaviorally equivalent to E010 additive/interaction at fixed nodes; verify before using results.

## First local steps (MSYS2 UCRT64)

From LOBE root:
```sh
R="$(pwd)/research/engine"
SF="$R/upstream/stockfish"
PIN=edb0d9db6731067ec50ce619ff372b463bc4dd5d
test "$(git -C "$SF" rev-parse HEAD)" = "$PIN" || exit 1
test -z "$(git -C "$SF" status --porcelain --untracked-files=no)" || exit 1
g++ -std=c++17 -Wall -Wextra -Werror -pedantic "$R/experiments/E020/test_qimo.cpp" -o /tmp/lobe-qimo-test
/tmp/lobe-qimo-test
mkdir -p "$R/results"
V=E-qimo
W="$R/results/e020-$V"
git -C "$SF" worktree add --detach "$W" "$PIN" || exit 1
git -C "$W" apply --check "$R/patches/E020-$V.patch" || exit 1
git -C "$W" apply "$R/patches/E020-$V.patch" || exit 1
make -C "$W/src" -j2 build ARCH=native COMP=mingw
```
On Linux omit COMP=mingw and use a matching native compiler for A. Repeat the worktree/build steps for B-promotion, C-attack, D-additive, F-magnitude and G-destructive only as needed; do not reuse a dirty worktree. Preserve baseline executable and full network hash. Verify perft 1–4 and Kiwipete depth3 for each candidate, independently of e000.py which expects clean baseline source. Review patches with Claude.

## Screen

First use E010's ten discovery roots as a smoke check, with fixed 100K nodes, 200 ms twice, one thread, 32 MiB hash, fresh game state and rotated serial ordering. No claim from those roots alone. Expand to ~100 mixed independent positions (all four feature strata, both colors, losing/winning/drawn, traps and ordinary controls). Freeze holdout by opening family, do not tune on it. Grade distinct moves against a frozen baseline at matched forced-root node limits; preserve bounds and mate scores, optionally deepen ambiguous cases. Only advance candidates with improved short-budget choices and no material latency regression; use 40 paired games at 10+0.1 for screening, not a precise Elo estimate. No automatic long tests.

See compare_variants.py in benchmarks. Output retains full UCI lines via existing analyse(), with no truncation; host-clock deadline timestamps remain a follow-up for E017. No E017 training or intervention in this experiment. Record binaries, compiler, NNUE, input hash, patch and actual elapsed time. Use the same build settings for every executable.
