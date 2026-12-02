# S016 Increment II — next native test

This is a candidate, not a speed claim. Use your existing verified SF19 network and the same compiler/toolchain used in Increment I. No archive from Increment I has been independently audited.

From LOBE root, PowerShell:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = "C:\path\to\nn-1a298aa575a0.nnue"
    $out = Join-Path $env:TEMP ("S016-live-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S016-RFC/run_live.py --net $net --out $out --make make --arch x86-64-avx2 --reps 3

Use mingw32-make instead of make if that is your existing executable. Choose the same supported SIMD architecture as your previous build. The runner uses Git archives of committed source in six separate directories, validates the network SHA-256 prefix and records its full hash, never alters your checkout's binaries, and stops on build or parity failure. It requires the existing compiler, make, Git and Python 3. No automatic games, app deployment or engine promotion. The stock Makefile may run its normal network check; supplying the correct file avoids intentional network downloads.

Builds: S000 pristine, OFF current macro-off, LIVE general sort, FAST <=16 insertion sort/identical-prefix shortcut, VERIFY and VERIFY_FAST with fatal coordinate/PSQT checks. Perft4, then fixed-depth13 and fixed-100K benchmarks, one thread, 32 MiB default. Use --hash 16 if that was the earlier protocol. Compare ordered root positions, individual bestmoves, normalized score/depth/node/PV lines and aggregate nodes. Verification summaries must show nonzero checked refreshes and no fallback. Timing begins only after the respective workload gate passes; 3 interleaved repetitions each OFF/LIVE/FAST by default, --reps 20 for a confirmation run. No VERIFY timing used in performance summary. Repetitions are bounded, not a promise of runtime. Use idle hardware. No PGO in this initial experiment. Raw logs and hashes are in the generated S016-RFC-live-results.zip (including on failure after directory creation). Upload that ZIP. A strict UCI trace mismatch halts even if harmless; inspect before relaxing.

Standalone test from Stockfish2LOBE directory:

    g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I engine/src/nnue experiments/S016-RFC/test_live.cpp -o rfc_live_test
    ./rfc_live_test

The native candidate uses vector count, not a calibrated cost model, for choosing delta versus rebuild. The FAST threshold of 16 is a provisional small-list engineering choice, not a tuned chess heuristic. Histograms from VERIFY establish whether it is appropriate. The verification oracle reconstructs from original active index order and the same piece-square tile. It checks all full-refresh lanes, not every other incremental path independently; full-search parity and special-move tests remain required. No measured speedup yet.
