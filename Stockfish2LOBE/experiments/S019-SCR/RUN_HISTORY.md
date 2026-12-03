# S019-H — history / cadence causal ablation

Run from LOBE root with the same compiler/NNUE/python-chess environment. Requires the exact complete S019-III replay ZIP; optional original S019-F referee ZIP. Earlier R1 and OBS ZIPs are not required because replay already includes the frozen schedule and full history.

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $replay = Read-Host "Full path to S019-SCR-replay-results.zip"
    $ref = Read-Host "Full path to S019-F-referee-results.zip"
    $out = Join-Path $env:TEMP ("S019-history-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_history_ablation.py --net $net --replay $replay --referee $ref --out $out --make make --arch native --smoke

Smoke: four frozen cases, five arms, 20 searches plus native correctness gates. Full run: remove --smoke, use a new output directory; 61 cases, 305 searches, 69.25M nominal root nodes. Same 32 MiB, one thread. P0 and R0 reproduction mandatory. Output S019-SCR-history-results.zip even if a post-build gate fails. No H1, N1, production deployment, automatic referee or matches. Standalone tests passed; native integration and Python runner execution pending.

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I Stockfish2LOBE/engine/src Stockfish2LOBE/experiments/S019-SCR/test_history_ablation.cpp -o test_h
    ./test_h
