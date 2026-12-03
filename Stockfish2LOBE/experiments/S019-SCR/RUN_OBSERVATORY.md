# S019-I — native decision observatory

PowerShell from LOBE root:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $out = Join-Path $env:TEMP ("S019-observe-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_observatory.py --net $net --out $out --make make --arch native

Requires existing Python chess environment (python-chess==1.999), Git, make and original compiler. Reuse prior verified NNUE path if external. Use mingw32-make if necessary. Full pinned network SHA checked. Three separate committed-source builds. All perft and bench gates before root sweeps. Default first 12 available archived E010 discovery roots, 5 budgets, 3 builds (up to 180 root searches; nominal cap 31.5M nodes). For integration screen add --limit 2 --budgets 50000 100000. Alternative --positions path.jsonl with id/root_fen/history/fen; validate every replay. No new competitive games or deep searches. Upload S019-SCR-observatory-results.zip even on failure. Logs, manifest, full replay corpus and per-root raw/parsed traces included; grade_candidates.json lists distinct chosen moves for later F004 grading. Do not treat reduced fail-low as proved false rejection, and do not use observer NPS as production speed.

Standalone kernel:
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I Stockfish2LOBE/engine/src Stockfish2LOBE/experiments/S019-SCR/test_scr.cpp -o scr_test
    ./scr_test

Standalone tests passed; full native build/runner not yet executed here. S019-A/B only; no interventions, geometry model, training or VOC deployed.
