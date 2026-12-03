# S019-H1 — direct history reinforcement

From LOBE root in PowerShell, same compiler, python-chess environment and pinned NNUE:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $hist = Read-Host "Full path to S019-SCR-history-results.zip"
    $ref = Read-Host "Full path to S019-F-referee-results.zip"
    $out = Join-Path $env:TEMP ("S019-h1-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_h1.py --net $net --history $hist --referee $ref --out $out --make make --arch native --smoke

Use actual archive paths. --referee optional; H archive exact known directional grades already reused. Smoke 16 searches/2.2M nominal root nodes plus gates. Remove --smoke and choose a new --out for full 244 searches/55.4M. Optional --h2 (not with --smoke) runs 488 extra single-table/leave-one-out searches only after full H1 equivalence; total 732 requests/166.2M nominal nodes. It reuses controls in same executable/run, not a cross-build assumption. Do not run H2 if equivalence_failed. No automatic deeper referee or matches. Upload S019-SCR-h1-results.zip even on failure. No production deployment.

Standalone: compile test_history_reinforcement.cpp with -std=c++17 -O2 -Wall -Wextra -Werror -pedantic and -I Stockfish2LOBE/engine/src. Kernel and frozen schedule validated locally; native integration pending.
