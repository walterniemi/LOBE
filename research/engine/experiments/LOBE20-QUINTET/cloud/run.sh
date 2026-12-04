#!/usr/bin/env bash
# Start or resume the QUINTET screen inside tmux session "lobe":
#   window "arena": validate, pilot (10 games) once, then the full 7000-game screen
#   window "scoreboard": refreshes every 10 accepted games
#   SMOKE=1 bash run.sh     one game in a fresh folder, in the foreground (checks the whole chain)
#   WORKERS=40 bash run.sh  change the worker count (allowed on resume: fixed nodes, speed only)
# Pause: touch $OUT/STOP (running games finish) or Ctrl+C in the arena window. Resume: rm STOP; bash run.sh
set -euo pipefail
LOBE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CODE="$LOBE/code"; IN="$LOBE/inputs"; LOGS="$LOBE/logs"
PY="${PY:-$LOBE/venv/bin/python}"
BUILD="${BUILD:-$LOBE/lobe20-quintet-build-cloud}"
WORKERS="${WORKERS:-36}"   # measured: one Python runner saturates at ~28-40 games (2026-12-04)
PAIRS="${PAIRS:-700}"
OUT="${OUT:-$LOBE/lobe20-quintet-100k-v1}"
SESSION=lobe
mkdir -p "$LOGS"

if [ "${SMOKE:-0}" = 1 ]; then
    OUT="$LOBE/smoke/$(date -u +%Y%m%dT%H%M%SZ)"; PAIRS=1
fi
COMMON=(--build "$BUILD" --audit "$BUILD/activation-audit.json" --openings "$IN/arena-openings-v1.epd"
        --exclude "$IN/exclusions-fen4.txt" --out "$OUT" --start 12501 --pairs "$PAIRS" --nodes 100000
        --workers "$WORKERS")

if [ "${SMOKE:-0}" = 1 ]; then
    "$PY" -u "$CODE/arena.py" "${COMMON[@]}" --pilot --run --limit 1
    "$PY" -u "$CODE/scoreboard.py" --out "$OUT"
    echo "Smoke check passed: one game played and scored in $OUT"
    exit 0
fi

if [ "${1:-}" = "--inside" ]; then            # runs in the tmux arena window
    set +e                                     # report failures instead of vanishing
    ulimit -n 65536 2>/dev/null || true
    log="$LOGS/arena.log"
    "$PY" -u "$CODE/arena.py" "${COMMON[@]}" 2>&1 | tee -a "$log"
    [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "VALIDATION FAILED: nothing started"; exit 1; }
    if [ "$(ls "$OUT"/games/001-*/accepted.json 2>/dev/null | wc -l)" -lt 10 ]; then
        "$PY" -u "$CODE/arena.py" "${COMMON[@]}" --pilot --run 2>&1 | tee -a "$log"
        [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "PILOT FAILED: inspect $OUT/games before resuming"; exit 1; }
    fi
    "$PY" -u "$CODE/arena.py" "${COMMON[@]}" --run 2>&1 | tee -a "$log"
    echo "arena exit ${PIPESTATUS[0]} (see $OUT/summary.json; if STOP exists, rm it and run run.sh to resume)"
    exit 0
fi

if tmux has-session -t "$SESSION" 2>/dev/null; then
    echo "tmux session '$SESSION' already exists: attach with  tmux attach -t $SESSION"; exit 1
fi
[ ! -e "$OUT/RUNNING" ] || { echo "$OUT/RUNNING exists: an arena is running (delete it only if none is)"; exit 1; }
[ ! -e "$OUT/STOP" ] || { echo "$OUT/STOP exists: rm it to resume"; exit 1; }
"$PY" -u "$CODE/arena.py" "${COMMON[@]}"     # validate before opening tmux

env_line="WORKERS=$(printf %q "$WORKERS") PAIRS=$(printf %q "$PAIRS") OUT=$(printf %q "$OUT") BUILD=$(printf %q "$BUILD") PY=$(printf %q "$PY")"
tmux new-session -d -s "$SESSION" -n arena \
    "$env_line bash $(printf %q "$CODE/cloud/run.sh") --inside; echo; echo 'Arena window idle; type exit to close.'; exec bash"
tmux new-window -t "$SESSION" -n scoreboard \
    "$(printf %q "$PY") -u $(printf %q "$CODE/scoreboard.py") --out $(printf %q "$OUT") --every-games 10 --until-idle; exec bash"
echo "Started: $WORKERS workers, $((PAIRS * 10)) games, output $OUT"
echo "Watch:  tmux attach -t $SESSION   (Ctrl-b n = next window, Ctrl-b d = detach; the run continues)"
