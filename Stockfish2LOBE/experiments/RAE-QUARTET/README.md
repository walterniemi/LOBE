# RAE-QUARTET — Four independent native Stockfish experiments

> **Build integrity correction (2026-12-03):** the original RAE 278-game run used pristine source in all arms. Exit-code-only patch checking could silently skip changes. This branch now initializes each build as a separate Git root, verifies every intended source target changed, reverses and reapplies byte-for-byte, and records source hashes after compilation. Use a new output directory; do not reuse the old build or tournament receipts. Direct absolute-path 100K bench comparisons are recorded for all four arms. A zero-difference trace is an unresolved activation question, not proof of equivalent strength.


Status: **source patches committed; full native compilation, search activation and playing strength not yet verified.** No Elo claim.

## Frozen baseline and isolation

- Pristine S000: `99cbdc174bba11581872255d325dc29d6fdb663b`
- Upstream Stockfish: `edb0d9db6731067ec50ce619ff372b463bc4dd5d`
- NNUE: `nn-1a298aa575a0.nnue`, SHA-256 `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2`
- Each arm starts from an independent archive of S000, not the current instrumented branch.
- CONTROL: no patch. Other arms: exactly one engine.patch. Never apply multiple patches.
- Existing editable engine, main and prior experimental branches remain untouched.
- GPL-3.0-or-later Stockfish source notices and license are retained by the build process.

| Arm | Intervention | Scope |
| --- | --- | --- |
| CONTROL | None | pristine native Stockfish |
| LOBE-01-REDUCE | One extra ply of existing LMR | narrow non-PV balanced N/B/R exchanges; one apparent legal forward nonchecking recapture |
| LOBE-02-DEFER | Move qualifying native good captures after good quiet moves, before native bad captures | non-PV main move picker; a conservative pre-move geometric proxy |
| LOBE-03-END | Cancel one existing LMR ply | same-type N/B/R capture removes sole geometric defender of another enemy non-pawn non-king piece |
| LOBE-04-MCV | One additional root LMR ply when prior search bounds justify a trial | nonleading root balanced same-type N/B/R captures with a plausible legal nonchecking recapture; no directional requirement |

### Design decisions and limitations

REDUCE is the original geometric hypothesis, adapted from RAE-MINI to the pristine S000 baseline. Native fail-high re-search stays intact, but false fail-lows remain possible. No evaluation or hard-pruning change.

DEFER uses the native bad-capture buffer with a reserved score sentinel and a distinct deferred stage. Deferred moves are emitted once and are not suppressed by the quiet-skip flag. It preserves TT, check evasions, ProbCut, qsearch and PV move-picker behavior. Its pre-move reply screen does not establish post-move legality or checking status; the ordinary search still validates legal moves.

END is deliberately a single local sole-defender proxy, **not the full offline END metric**. It examines at most two geometric defended pieces in square order. The extra depth is limited to an existing reduction, and never exceeds nominal depth. It can cost nodes, miss network disruption, or prioritize irrelevant defenders.

MCV learns conservative alpha bounds from completed native root fail-lows at two consecutive root depths. It uses the larger recorded upper bound, requires a gap of 128 internal Value units below current alpha, and requires a later root move at root depth >=6. These are heuristic search bounds, not ground truth or centipawn-calibrated thresholds. Evidence resets when used or contradicted. Stable low competitors may not qualify if alpha has not increased sufficiently; activation could be very sparse. No extra evaluation, TT probe or recursive investigation.

All variants preserve native legality, evaluation, qsearch and native adaptive re-search; none uses hard move exclusion. Search tree changes can affect subsequent native pruning and histories. The tournament restricts play to single thread, standard chess, MultiPV1 native full strength, fixed nodes or fixed movetime. No claim of safety in other configurations.

The four patches have been checked against the exact S000 source context and hunk counts. This is static verification only. Build and runtime gates must be run locally. No activation counters are compiled into competitive binaries; activation and candidate-attributed resource accounting need separate profiling before interpreting null results.

## Build (Windows PowerShell)

From the LOBE repository:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $build = Join-Path $env:TEMP ("RAE-QUARTET-build-" + (Get-Date -Format yyyyMMdd-HHmmss))
    py -3 -u Stockfish2LOBE/experiments/RAE-QUARTET/build.py --net "$net" --out "$build" --make "C:/msys64/usr/bin/make.exe" --arch native

If the net is outside the repository, set $net to its actual path. A full Git history containing S000, compatible C++ compiler and make tool are required. Each build uses a clean archive and one reversible patch, checks application and reverse application, records source/network/patch/binary identity, and verifies all 20 perft4 root splits (197281 total nodes). The runner stops on any error. Perft is a move-generation gate, not a search-strength or activation test.

## Paired matches

Install python-chess if needed:

    py -3 -m pip install python-chess

Use a preselected PGN opening suite independent of tuning. Each PGN game is treated as an opening line, starting from the standard initial board, not a full game. At least the requested number of distinct lines must be present. Freeze the same suite and seed for both match modes. Do not select openings using variant outcomes.

    $openings = Read-Host "Path to frozen opening-line PGN"
    $nodesOut = Join-Path $env:TEMP ("RAE-QUARTET-nodes-" + (Get-Date -Format yyyyMMdd-HHmmss))
    py -3 -u Stockfish2LOBE/experiments/RAE-QUARTET/tournament.py --build "$build" --openings "$openings" --out "$nodesOut" --mode nodes --nodes 100000 --pairs 20
    $timeOut = Join-Path $env:TEMP ("RAE-QUARTET-time-" + (Get-Date -Format yyyyMMdd-HHmmss))
    py -3 -u Stockfish2LOBE/experiments/RAE-QUARTET/tournament.py --build "$build" --openings "$openings" --out "$timeOut" --mode time --ms 200 --pairs 20

Start with --pairs 2 as an integration smoke match (16 games). Twenty pairs = 40 games per arm, 160 games total per mode; exploratory only, not sufficient to resolve small Elo gains. Use larger preregistered matches if warranted.

All four arms play CONTROL with reversed colors and the same opening lines. Games run serially, with fresh engine processes and 32 MiB hash per engine. The 200 ms condition is equal requested UCI movetime, not exact CPU time; both actual engine time and measured wall time are recorded. Standard chess draw claims are automated. Games reaching the ply cap are marked censored (not scored as draws); only complete uncensored pairs contribute to the descriptive score, Elo and pair-bootstrap interval. Censoring can bias these estimates; report rates and investigate.

## Evidence outputs

- build-manifest.json and logs: source/binary/network identity, commands, perft and patch logs.
- games.pgn: full game histories, outcome/termination, per-move search comments.
- moves.jsonl: pre-move FEN, SAN, UCI, capture/recapture, side, depth, nodes, NPS, elapsed time, evaluation and PV.
- manifest.json: frozen openings, seed, match schedule, provenance, all game outcomes.
- summary.json: W/D/L, score, descriptive Elo, opening-pair score bootstrap and pentanomial.

After the matches, archive the entire output directories for game analysis. Independent deep referee regret, exchange geometry/coordination analysis and detailed activation/re-search counts are later diagnostics; the current match runner does not claim to measure them directly.

Do not combine successful mechanisms until their independent results are established. Preserve and report null results.
