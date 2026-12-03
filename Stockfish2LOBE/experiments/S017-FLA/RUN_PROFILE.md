# S017 Increment I — Native observation

PowerShell, from LOBE root:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $out = Join-Path $env:TEMP ("S017-profile-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S017-FLA/run_profile.py --net $net --out $out --make make --arch native

Use previous verified network path if external, mingw32-make if necessary, same compiler and ARCH=native/32 MiB/1 thread as prior experiment. Three isolated builds S000/OFF/PROFILE, perft4 and D13/N100K exact search signatures (including hashfull). No timing repetitions or matches; this is observation only. The runner reuses S016 archive/build/signature helpers. Output S017-FLA-profile-results.zip; upload even if failed. Profile diagnostics issues remain in manifest. See SPEC.md for counter definitions.

Standalone test:
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I Stockfish2LOBE/engine/src/nnue Stockfish2LOBE/experiments/S017-FLA/test_fla.cpp -o fla_test
    ./fla_test

Standalone kernel tested with g++ 14.2.0 and UBSan. Native integration and runner not yet executed here. No speed claim.
