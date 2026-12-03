# S017 Increment II — Register-resident fusion test

From LOBE root in PowerShell:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $out = Join-Path $env:TEMP ("S017-tile-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S017-FLA/run_tile.py --net $net --out $out --make make --arch native --reps 8

Reuse the previous verified network path if it is outside the checkout. Use mingw32-make if required. Initial candidates require fixed-width SIMD (e.g. AVX2, NEON), not scalar or RVV. Same toolchain/32 MiB/1 thread as Increment I. Eight builds (S000, OFF, T2S/T2A/T23 and three VERIFY variants); perft splits, full UCI search signatures including hashfull, D13/N100K. All gates before timing. Eight repetitions rotate four timed configurations; --reps 4 for shorter screen, --reps 20 for confirmation. No games or app deployment.

Output: S017-FLA-tile-results.zip, raw logs and manifest including fallback and verified checkpoint counts, paired NPS, hashes and commands. Upload even on failure. Verification runs original sequential code and checks each fused perspective checkpoint's 1024 lanes and 8 PSQT buckets; no timing claims from VERIFY. Original paths remain fallback, no RFC. Logical saved load bytes are not physical traffic. No native compilation or speed result yet.

Standalone test from LOBE root:

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I Stockfish2LOBE/engine/src/nnue Stockfish2LOBE/experiments/S017-FLA/test_tile.cpp -o fla_tile_test
    ./fla_tile_test
