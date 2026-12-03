# H4-A1 — live cached history reconstruction

From LOBE root, PowerShell (original compiler/python-chess setup):

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $h1 = Read-Host "Full path to S019-SCR-h1-results.zip"
    $out = Join-Path $env:TEMP ("S019-h4a-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_h4a.py --net $net --h1 $h1 --out $out --make "C:/msys64/usr/bin/make.exe" --arch native --smoke

Smoke tests four cases (including one non-TT abstention), 12 root searches/1.65M nominal plus native perft and benches. Full base: remove --smoke and choose new --out, 183 searches/41.55M. Optional full selective strength equivalence: add --strength --h2b "C:/actual/path/S019-SCR-h2b-results.zip" to a full run, adds 192 searches/43.2M after full base parity. Total 375/84.75M plus gates. The H1 journal is an oracle in Python only; engine receives timing selector and mask/dose only. No updated-evidence reconstruction, predictive selector, or referee extension in this increment. Upload S019-SCR-h4a-results.zip even if post-initialization validation fails. Native integration still pending.

Standalone: g++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I Stockfish2LOBE/engine/src Stockfish2LOBE/experiments/S019-SCR/test_live_history.cpp -o test_live_history
