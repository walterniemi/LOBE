# S019-II — Controlled R1 search recovery

Run from the LOBE root in PowerShell (existing python-chess environment):

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $out = Join-Path $env:TEMP ("S019-r1-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_r1.py --net $net --out $out --make make --arch native

Optional strongly recommended: add --observatory "C:/path/S019-SCR-observatory-results.zip" (the completed Increment I ZIP). This verifies each live admission against the archived baseline visit. Requires the same roots, budgets, network and hash. If exact archive-event matching fails, inspect logs before changing the gate. Use --limit 2 --budgets 25000 100000 for the initial short screen. Reuse verified network path if external. Same 32 MiB/one thread/compiler; mingw32-make if necessary. Default seed 19029, frozen for primary screen. Full default corpus has ten roots x five budgets x six builds = 300 fresh root searches, nominal 52.5M nodes plus correctness benchmarks. No automated deep referee or competitive play.

Output S019-SCR-r1-results.zip with raw UCI/stderr, manifest, paired choices, intervention counters, full replay corpus and grade_candidates.json. Upload even on failure. Scores are native internal units except UCI lines; crossing alpha is not proof of superior chess. Equal node cap not equal time. Random control only approximately frequency-calibrated to MG, not matched actual frequency or cost; no-fire and harmful cases remain part of intention-to-treat evaluation.

Standalone:

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I Stockfish2LOBE/engine/src Stockfish2LOBE/experiments/S019-SCR/test_r1.cpp -o scr_r1_test
    ./scr_r1_test

Standalone policy tests passed; full native build and runner execution pending. Do not deploy any candidate before independent referee/equal-time confirmation.
