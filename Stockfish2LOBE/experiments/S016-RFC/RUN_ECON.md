# S016 Increment III — economic admission test

Run from LOBE root in PowerShell:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $out = Join-Path $env:TEMP ("S016-econ-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S016-RFC/run_econ.py --net $net --out $out --make make --arch native --reps 6

Use your existing toolchain (mingw32-make if necessary) and original network path. Prior manifest used ARCH=native, 32 MiB hash, one thread. Six repetitions rotate six timing builds across each order position. Use --reps 3 for a shorter screening run or --reps 20 for follow-up; no automatic matches.

Eleven separate builds: pristine S000, OFF, frozen II_LIVE, E0/E4/E8/MEMO and four VERIFY variants. Perft4 and D13/N100K exact UCI parity including hashfull; all workload gates before timing. VERIFY checks every full-refresh lane and PSQT, validates bypass count and vector count against histogram, and rejects fallback or MEMO delta. Timing compares only OFF, II_LIVE and four candidates, not verification builds. Reports median NPS and each paired relative change. Native integration has not been executed here. No claim of speedup.

Output: S016-RFC-econ-results.zip contains manifest and raw logs, including on failure after initialization. Upload ZIP even on failure. No executable or net binary included. See SPEC.md for policy semantics. E0/4/8 use same general sort as II_LIVE; MEMO uses E4 admission and exact multiset-only reuse. Fixed thresholds are workload-derived experimental arms, not tuned chess heuristics. A bypass retains previous valid slot; a rebuild still constructs separate relational sums. Special-move differential verification and ARM64 remain separate promotion gates.

Standalone kernel:
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I Stockfish2LOBE/engine/src/nnue Stockfish2LOBE/experiments/S016-RFC/test_econ.cpp -o rfc_econ_test
    ./rfc_econ_test
