# S019-H2B / H3

From LOBE root in PowerShell, use original network, H1/H2 ZIP and S019-F referee ZIP. Python 3.10+ and existing python-chess environment.

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $h1 = Read-Host "Full path to S019-SCR-h1-results.zip"
    $ref = Read-Host "Full path to S019-F-referee-results.zip"
    $out = Join-Path $env:TEMP ("S019-h2b-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_h2b.py --net $net --h1 $h1 --referee $ref --out $out --make make --arch native --smoke

Use your previous make path if necessary (e.g. C:/msys64/usr/bin/make.exe). If you have the prior H1 engine executable, add --engine "C:/path/to/H1/Stockfish2LOBE/engine/src/stockfish.exe"; its SHA must match and NNUE must already be beside it. This avoids rebuild and ten-mask revalidation. Without --engine the runner builds the pinned original H1 source and compares binary SHA. Identical SHA: three controls per case; differing SHA: all ten old masks must reproduce before new tests.

After smoke passes, remove --smoke and use new --out. Add --h3 only if you also want the full prespecified C and L+C strength sweep (610 additional root searches). H2B alone: 549 root requests/124.65M nominal nodes if exact binary; otherwise 976/221.6M. Full combined: 1159/263.15M or 1586/360.1M, plus disabled gates. No deep referee runs or matches.

Upload S019-SCR-h2b-results.zip even on a failure after output initialization. factorial_cases.json distinguishes archive and rerun results; factorial_attribution.json contains strict and separate directional Shapley/pair interactions. Optional strength_cases.json plus manifest strength summary. New move grades exported separately. Unresolved never treated as zero. Offline tests passed; native execution pending.
