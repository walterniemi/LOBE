# H4-A2 — unified cached and updated evidence reconstruction

From LOBE root, PowerShell (same compiler and python-chess environment):

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $h1 = Read-Host "Full path to S019-SCR-h1-results.zip"
    $h4a = Read-Host "Full path to S019-SCR-h4a-results.zip"
    $out = Join-Path $env:TEMP ("S019-h4a2-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_h4a2.py --net $net --h1 $h1 --h4a $h4a --out $out --make "C:/msys64/usr/bin/make.exe" --arch native --smoke

Six cases, 18 root searches/4.35M nominal, plus disabled gates. Use fresh --out, remove --smoke for unified 183 searches/41.55M. Or --updated-only for 39 searches/9.15M only. After smoke succeeds, optionally run unified with --strength --h2b "C:/actual/path/S019-SCR-h2b-results.zip" (427/96.95M plus gates). No expensive referee runs or matches. Upload S019-SCR-h4a2-results.zip even if a gate fails after initialization. Native build and live equivalence pending; standalone eligibility and offline reference/parser tests passed. No production enablement.
