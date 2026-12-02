#!/usr/bin/env bash
set -euo pipefail
cd "$(cygpath -u "$LOBE_ROOT")"
R="$(pwd)/research/engine"
SF="$R/upstream/stockfish"
W="$(cygpath -u "$LOBE_N002_BUILD")"
PATCH="$(cygpath -u "$LOBE_N002_PATCH")"
NET="$(cygpath -u "$LOBE_N002_NET")"
PIN=edb0d9db6731067ec50ce619ff372b463bc4dd5d
test "$(git -C "$SF" rev-parse HEAD)" = "$PIN"
test -z "$(git -C "$SF" status --porcelain --untracked-files=no)"
test "$(git hash-object "$PATCH")" = f5ae9ee9bfbaaa7bba00060a2b829b3e6dd5f5db
git -C "$SF" worktree add --detach "$W" "$PIN"
git -C "$W" apply --check "$PATCH"
git -C "$W" apply "$PATCH"
cp "$NET" "$W/src/nn-61e7af4bb97d.nnue"
g++ --version
make -C "$W/src" -j2 build ARCH=x86-64-avxvnni COMP=mingw
