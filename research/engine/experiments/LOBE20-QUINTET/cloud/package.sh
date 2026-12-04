#!/usr/bin/env bash
# Pack the cloud results into ONE file (fast to copy to Windows; thousands of small files are slow over scp).
#   bash package.sh                  results + build/audit evidence + logs (no binaries)
#   WITH_BINARIES=1 bash package.sh  also the six competitive executables (each embeds the network)
set -euo pipefail
LOBE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BUILD="${BUILD:-$LOBE/lobe20-quintet-build-cloud}"
OUT="${OUT:-$LOBE/lobe20-quintet-100k-v1}"
[ ! -e "$OUT/RUNNING" ] || { echo "The arena is still running: touch $OUT/STOP, wait for it to exit, then package"; exit 1; }
cd "$LOBE"
b="$(basename "$BUILD")"; o="$(basename "$OUT")"
list="$LOBE/logs/package-files.txt"
{
    find logs -type f ! -name package-files.txt
    echo inputs/SHA256SUMS; echo inputs/expected-bench.json
    echo "$b/build-manifest.json"; echo "$b/activation-audit.json"
    find "$b" -mindepth 2 -maxdepth 2 -name '*.log'
    [ -d "$o" ] && find "$o" -type f
    [ -d smoke ] && find smoke -type f
    if [ "${WITH_BINARIES:-0}" = 1 ]; then
        for e in CONTROL DISSENT-G1 DISSENT-G3P DISSENT-G3X DEFER-G2I ANCHOR-G2P; do echo "$b/$e/src/stockfish"; done
    fi
} > "$list"
pkg="lobe20-quintet-cloud-results-$(date -u +%Y%m%dT%H%MZ).tar.gz"
tar -czf "$pkg" -T "$list"
sha256sum "$pkg" > "$pkg.sha256"
echo "Package: $LOBE/$pkg ($(du -h "$pkg" | cut -f1), $(wc -l < "$list") files)"
cat "$pkg.sha256"
