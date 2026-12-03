# H4B5 — frozen independent decision utility experiment

No native C++ changes. This runner builds the exact H4-B native source 922bbe7f71765180e4d1271345c9311cb4dc7bcf. Keep the original frozen corpus directory (all four JSONLs plus manifest), not a resampled corpus. It must match the manifest bytes in the completed pilot ZIP. Only the remaining 48 development roots are searched.

PowerShell from repository root:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    python Stockfish2LOBE/experiments/S019-SCR/test_h4b5.py
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $h4a2 = Read-Host "Path to S019-SCR-h4a2-results.zip"
    $pilot = Read-Host "Path to original S019-SCR-h4b-results.zip"
    $corpus = Read-Host "Path to ORIGINAL frozen 120-family corpus directory"
    $out = Join-Path $env:TEMP ("S019-h4b5-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_h4b5.py --net $net --h4a2 $h4a2 --pilot $pilot --corpus $corpus --out $out --make "C:/msys64/usr/bin/make.exe" --arch native --actions
    explorer.exe $out

Single worker deliberately (diagnostic wall-time measurement, not production CPU-cycle proof). Remove --actions for discovery only; a completed active run is required for evaluation. Upper bound 384 independent searches/38.4M nominal plus 12 historical/2.9M and disabled correctness benchmarks. All selection frozen before active outcomes. Upload S019-SCR-h4b5-results.zip even on initialized failure. Do not modify runner, corpus, protocol or engine source. No automatic referee.

After reviewing task count (if >24, review whole queue before adding --approve-large-queue), explicitly run blinded grading:

    $results = Join-Path $out "S019-SCR-h4b5-results.zip"
    $reference = Read-Host "Path to S019-F-referee-results.zip"
    $engine = Read-Host "Path to pinned referee stockfish.exe"
    $refout = Join-Path $env:TEMP ("S019-h4b5-referee-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/run_h4b5_referee.py --results $results --corpus $corpus --pilot $pilot --reference $reference --engine $engine --net $net --out $refout --workers 4

Default requires original S019-F executable SHA 8f46363832337499757de9a64d0d1c74ccab7dd0a97680a1c896ba74637c6854. If unavailable, explicitly use --use-pilot-referee for the exact newer H4-B pilot referee SHA e0bf17f42d1cba23c17b514c27dff36bc5303174e149facf1774d769828ee63a. Never mix engines within the experiment. Each binary/network checked before and after each task. Upload the resulting referee-results.zip.

    $refzip = "$refout-referee-results.zip"
    $evalout = Join-Path $env:TEMP ("S019-h4b5-eval-" + (Get-Date -Format yyyyMMdd-HHmmss))
    python Stockfish2LOBE/experiments/S019-SCR/evaluate_h4b5.py --results $results --corpus $corpus --pilot $pilot --referee $refzip --out $evalout

If zero changed tasks, omit --referee. Evaluator audits raw discovery, actions, selection, queue and grading; emits report.json and opportunities.jsonl. Complete grading required (unresolved permitted and penalized). Holdout remains untouched. Equal-time deployment benchmark remains a separate future experiment.
