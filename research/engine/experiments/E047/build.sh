#!/usr/bin/env bash
set -euo pipefail
cd "$(cygpath -u "$LOBE_ROOT")"
R="$(pwd)/research/engine"
SF="$R/upstream/stockfish"
W="$(cygpath -u "$LOBE_E047_BUILD")"
PIN=edb0d9db6731067ec50ce619ff372b463bc4dd5d
test "$(git -C "$SF" rev-parse HEAD)" = "$PIN"
test -z "$(git -C "$SF" status --porcelain --untracked-files=no)"
git -C "$SF" worktree add --detach "$W" "$PIN"
git -C "$W" apply --check --ignore-space-change "$R/patches/E047-P-promotion-ready.patch"
git -C "$W" apply --ignore-space-change "$R/patches/E047-P-promotion-ready.patch"
cp "$SF/src/nn-1a298aa575a0.nnue" "$W/src/"
g++ --version
make -C "$W/src" -j2 build ARCH=native COMP=mingw
