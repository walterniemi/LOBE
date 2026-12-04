#!/usr/bin/env bash
# LOBE-20 QUINTET cloud setup (Ubuntu 24.04, run as root from anywhere after unpacking the bundle).
#   1 packages + Python venv   2 bundle input hashes   3 machine record   4 pinned SF20 source
#   5 verified network         6 16 native builds with all gates         7 bench identity with the
#   locally verified Windows build   8 activation audit (required by arena.py)
# Safe to re-run: finished steps are skipped. Never bypasses a failed gate.
set -euo pipefail
LOBE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CODE="$LOBE/code"; IN="$LOBE/inputs"; LOGS="$LOBE/logs"
SRC="$LOBE/sf20-src"; BUILD="${BUILD:-$LOBE/lobe20-quintet-build-cloud}"; PY="$LOBE/venv/bin/python"
BASE=96b1f64ec4b4bf725e6e5443fe99d14bac003f81
NET=nn-cffaa7088d7d.nnue
NET_SHA=cffaa7088d7df0b0399bab6b7cc9116f928262890d32f9d28cdfe8a118709ee4
JOBS="$(nproc)"
mkdir -p "$LOGS"
exec > >(tee -a "$LOGS/setup.log") 2>&1
echo "LOBE-20 cloud setup $(date -u +%FT%TZ) in $LOBE"

echo "== 1/8 packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q build-essential git python3 python3-venv tmux curl ca-certificates
[ -x "$PY" ] || python3 -m venv "$LOBE/venv"
"$PY" -m pip install -q chess==1.11.2

echo "== 2/8 bundle inputs"
(cd "$IN" && sha256sum -c SHA256SUMS)

echo "== 3/8 machine"
{ date -u; uname -a; echo; lscpu; echo; free -g; echo; g++ --version | head -1; "$PY" --version; } > "$LOGS/machine.txt"
grep -E "^Model name|^CPU\(s\)|^Thread\(s\) per core|^Core\(s\) per socket" "$LOGS/machine.txt"
grep -qw avx2 /proc/cpuinfo || { echo "CPU lacks AVX2: unexpected for a G7 plan"; exit 1; }

echo "== 4/8 Stockfish source $BASE"
[ -d "$SRC/.git" ] || git clone -q https://github.com/official-stockfish/Stockfish.git "$SRC"
git -C "$SRC" -c advice.detachedHead=false checkout -q "$BASE"
[ "$(git -C "$SRC" rev-parse HEAD)" = "$BASE" ]

echo "== 5/8 network $NET"
if [ ! -f "$LOBE/$NET" ]; then
    for url in "https://tests.stockfishchess.org/api/nn/$NET" "https://github.com/official-stockfish/networks/raw/master/$NET"; do
        if curl -fsSL --retry 3 -o "$LOBE/$NET.part" "$url"; then mv "$LOBE/$NET.part" "$LOBE/$NET"; break; fi
    done
fi
echo "$NET_SHA  $LOBE/$NET" | sha256sum -c -

echo "== 6/8 builds: CONTROL + 15 twins, ARCH=native, $JOBS jobs (gates: perft4, bench 1473344, OFF = CONTROL, COUNT = COMP)"
if [ -f "$BUILD/build-manifest.json" ] && grep -q '"status": "verified_builds"' "$BUILD/build-manifest.json"; then
    echo "already built and verified: $BUILD"
elif [ -e "$BUILD" ]; then
    echo "$BUILD exists but is not verified: inspect it, then rerun with BUILD=$LOBE/lobe20-quintet-build-cloud2"; exit 1
else
    "$PY" -u "$CODE/build.py" --source "$SRC" --net "$LOBE/$NET" --out "$BUILD" --make make --cxx g++ --arch native --jobs "$JOBS"
fi
echo "resolved arch: $(grep -o 'DARCH=[a-z0-9-]*' "$BUILD/CONTROL/build.log" | head -1 | cut -d= -f2)"

echo "== 7/8 identity: all 16 bench node counts must equal the locally verified Windows build"
"$PY" - "$BUILD/build-manifest.json" "$IN/expected-bench.json" <<'EOF'
import json, sys
got = {k: v["bench"] for k, v in json.load(open(sys.argv[1]))["builds"].items()}
want = json.load(open(sys.argv[2]))
bad = {k: (got.get(k), v) for k, v in want.items() if got.get(k) != v}
if bad or set(got) != set(want):
    sys.exit(f"FAIL: cloud engines differ from the verified local engines: {bad or set(got) ^ set(want)}")
print(f"PASS: {len(got)} builds play exactly as the verified local engines (bench node counts identical)")
EOF

echo "== 8/8 activation audit (OFF/CONTROL and COUNT/COMP trace parity, natural activation)"
if [ -f "$BUILD/activation-audit.json" ] && "$PY" -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))["passed"] is True else 1)' "$BUILD/activation-audit.json"; then
    echo "already passed: $BUILD/activation-audit.json"
else
    "$PY" -u "$CODE/activation_audit.py" --build "$BUILD" --positions "$IN/diagnostic-376.epd" \
        --out "$BUILD/activation-audit.json" --count 128 --workers "$((JOBS / 2))"
fi
echo
echo "Setup complete. Next: SMOKE=1 bash $CODE/cloud/run.sh   (one game), then: bash $CODE/cloud/run.sh"
