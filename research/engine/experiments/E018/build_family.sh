#!/usr/bin/env bash
set -euo pipefail
cd "$(cygpath -u "$LOBE_ROOT")"
R="$(pwd)/research/engine"
SF="$R/upstream/stockfish"
W="$(cygpath -u "$LOBE_E018_BUILD")"
PIN=edb0d9db6731067ec50ce619ff372b463bc4dd5d
test "$(git -C "$SF" rev-parse HEAD)" = "$PIN"
test -z "$(git -C "$SF" status --porcelain --untracked-files=no)"
g++ -std=c++17 -Wall -Wextra -Werror -pedantic "$R/experiments/E018/test_family.cpp" -I "$R/experiments/E018" -o "$W-policy-test.exe"
"$W-policy-test.exe"
git -C "$SF" worktree add --detach "$W" "$PIN"
for p in E020-F-magnitude E018-root-relief E018-family; do
  git -C "$W" apply --check --ignore-space-change "$R/patches/$p.patch"
  git -C "$W" apply --ignore-space-change "$R/patches/$p.patch"
done
cp "$SF/src/nn-1a298aa575a0.nnue" "$W/src/"
g++ --version
make -C "$W/src" -j2 build ARCH=native COMP=mingw
