# S019-III causal replay and provenance

Requires the exact completed Increment I and R1 ZIPs (SHA-256 checked), existing Python chess environment, pinned NNUE, and same compiler/architecture as previous runs. Optional exact S019-F archive reuses existing directional grades; new pairs remain ungraded. From LOBE root:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $out = Join-Path $env:TEMP ("S019-replay-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_replay.py --net $net --r1 "C:/path/S019-SCR-r1-results.zip" --observatory "C:/path/S019-SCR-observatory-results(1).zip" --referee "C:/path/S019-F-referee-results.zip" --out $out --make make --arch native --smoke

Replace ZIP paths with actual local files. Remove --smoke and choose a new --out for the 108-case, 324-search full screen. Smoke is four prespecified events, 12 searches; all builds/perft/bench gates still run. Output S019-SCR-replay-results.zip even on failure. Do not relax exact reproduction gates to achieve a result. No new referee search, N1, suppression, or production policy.

Standalone: compile test_replay.cpp with -I Stockfish2LOBE/engine/src and C++17; optimized and UBSan kernel tests passed. Native integration pending.

The optional referee archive is used for all pairs with known successor checkpoint grades, after verifying original directional verdicts. New moves are exported for later grading.
