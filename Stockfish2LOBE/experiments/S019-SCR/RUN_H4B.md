# H4-B independent opportunity pilot

Requires same Python/python-chess, compiler and network as H4A2. Supply a NEW standard-start PGN or zipped PGN (not the already-used TWIC1671), plus known prior position JSONLs, prior PGNs and opening EPD files. Builder automatically excludes H4A2 positions, E010 discovery and repository research/engine/evidence PGNs. Include prior F003/E018/E025 positions and local games/opening files; exclusions cannot cover unknown data. No downloads or grading launched by these scripts.

From repository root, PowerShell:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $h4a2 = Read-Host "Full path to S019-SCR-h4a2-results.zip"
    $source = Read-Host "Full path to NEW PGN or zipped PGN"
    $oldPositions = (Read-Host "Prior position JSONL paths separated by semicolons").Split(";") | ForEach-Object { $_.Trim() }
    $oldGames = (Read-Host "Prior PGN paths separated by semicolons").Split(";") | ForEach-Object { $_.Trim() }
    $oldOpenings = (Read-Host "Prior EPD paths separated by semicolons").Split(";") | ForEach-Object { $_.Trim() }
    $corpus = Join-Path $env:TEMP ("S019-h4b-corpus-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/build_h4b_corpus.py --source $source --h4a2 $h4a2 --exclude-jsonl $oldPositions --exclude-pgn $oldGames --exclude-epd $oldOpenings --out $corpus

Freeze 72 development, 24 validation, 24 locked holdout; only 24 predetermined development pilot rows are searched. No automatic resampling after outcomes. Insufficient unique paths fails rather than relaxes quota.

    $out = Join-Path $env:TEMP ("S019-h4b-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_h4b.py --net $net --h4a2 $h4a2 --corpus $corpus --out $out --make "C:/msys64/usr/bin/make.exe" --arch native --actions
    explorer.exe $out

Default without --actions: 48 pilot searches / 4.8M nodes nominal. --actions: up to 288 / 28.8M, only after full observation parity and all selections frozen. Both add disabled benchmarks and 12 historical regression searches (six cases OBS/ALL100); optional --regression expands to 122 historical searches. No locked holdout or validation searches. Archive S019-SCR-h4b-results.zip includes raw logs, selections, manifests and if actions enabled a blind referee queue (not executed). Upload archive even if an initialized run fails. Full native build not yet run at preparation time.
