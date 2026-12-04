# SCP-QUARTET — Selective Complexity Preservation

> **Build integrity correction (2026-12-03):** the original RAE 278-game run used pristine source in all arms. Exit-code-only patch checking could silently skip changes. This branch now initializes each build as a separate Git root, verifies every intended source target changed, reverses and reapplies byte-for-byte, and records source hashes after compilation. Use a new output directory; do not reuse the old build or tournament receipts. Native policy activation must be tested with MultiPV2 using the SCP harness; ordinary MultiPV1 bench is not an activation test.


Four independent experiments from pristine Stockfish S000. No RAE-QUARTET mechanism is inherited. **Experimental code committed; native compilation, policy tests and match execution remain pending.** No Elo claim.

## Baseline and implementation

S000: `99cbdc174bba11581872255d325dc29d6fdb663b`; upstream `edb0d9db6731067ec50ce619ff372b463bc4dd5d`.
NNUE: `nn-1a298aa575a0.nnue`, SHA-256 `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2`.

| Arm | Only intervention | Implementation |
| --- | --- | --- |
| LOBE-05-CONVERGE | One extra ply of an existing root LMR for a converged exchange near a stable quiet leader | independent native patch |
| LOBE-06-EXPLORE | Cancel one existing root LMR ply for a competitive quiet alternative with less search effort and stable exchange fallback | independent native patch |
| LOBE-07-PRESERVE | Select a quiet alternative over a routine exchange within 5 cp | independent Python root selection policy using unmodified S000 |
| LOBE-08-PRESSURE | Select equivalent root alternative with larger opponent reply gap | independent Python root selection policy using unmodified S000 |

The policy arms are not separate modified native executables. They use the identical pristine binary, with distinct runnable root policies in the tournament harness. This makes verification and final decision costs explicit. No simultaneous activation, no NNUE changes, no hard move pruning.

### Native evidence and guards

05/06 use native MultiPV2 because single-PV fail-low scores are not exact candidate scores. They record only two completed in-window PV results per finished iteration, with increasing actual aspiration-adjusted search depths and consecutive root iteration tags; no extrapolation to D48. Three observations with a maximum 15 cp spread define a stable leader. 05 additionally requires a stable exchange within 10 cp of that leader, a nonleading reduced probe with depth >=3, equal material, nonnegative static evaluation, and a sole plausible legal nonchecking recapture with no apparent same-square continuation. 06 requires the stable leader to be a same-type N/B/R capture followed by a same-square PV reply; this is a proxy for an exchange, not proof of tactical safety. It requires a prior competitive quiet alternative within 15 cp and less than half the leader's cumulative root effort, and reduces its native reduction by one ply without extending beyond nominal depth. Candidates touched by the intervention do not contribute fresh convergence evidence at that iteration. Other candidates can still be influenced indirectly by the changed search tree. Both preserve native fail-high re-search, which cannot eliminate false fail-lows.

Native arms activate only in full-strength one-thread unrestricted MultiPV2 fixed-node or movetime searches, no root TB, no mate/depth/ponder/infinite/clock-managed search. The gates are intentionally narrow; activation may be sparse. These are experimentally selected thresholds, not calibrated optimal values. Native intervention counters are not yet included.

### Root policy evidence and budget

07/08 consume same-depth, ordered, exact (non-bound, non-mate) pairs of native PV reports, depth >=5, with the native final bestmove still matching the leading move and no contradictory latest leader score. If comparable evidence is missing, abstain. Exact here means exact within the engine's selective search, not game-theoretic truth.

07 requires equal piece counts, no check or preceding capture, a 0–50 cp native leader, a nonnegative quiet alternative within 5 cp, and a normal same-type N/B/R capture with a plausible legal nonchecking same-square recapture in the native PV. Preserves material only as a complexity proxy, not as proof of practical value.

08 is exchange-neutral. It spends initially 70% of the nominal budget on root MultiPV2. If the root pair is within 5 cp and both are nonnegative (leader <=50 cp, no check), it splits remaining budget between two child MultiPV2 probes. It requires both complete reply pairs at the same depth and best-reply scores within 35 cp of the negated root scores. It selects the alternative only if its best/second reply gap is at least 25 cp larger. The gap is not an opponent error probability or a full reply distribution. If no root pair qualifies, remaining resources are used for native single-PV root continuation instead. If child verification fails, retain the initial native bestmove. The policy uses no PRESERVE mechanism.

All probe allocations count toward the requested per-move budget. Node accounting uses reported UCI nodes, not exact CPU instructions; native stop checks may overshoot. Time mode uses a wall deadline to compute remaining requested movetime, but UCI and scheduling overhead may still cause overruns. Record actual reported nodes and wall time rather than claiming an exact hard cap.

## Controls and competition

CONTROL is unmodified S000 with native single-PV search. MATCH-05 and MATCH-06 use pristine S000 with MultiPV2, so the native patches are compared with identical search configuration. MATCH-07 performs the same root verification and retains native choice. MATCH-08 executes the identical root and child verification schedule and retains native choice (including the native continuation when no pair qualifies). Matched controls distinguish the new mechanism from the overhead of its information acquisition. Test against both vanilla and matched controls; never pool the two outcomes as one result.

The build runner constructs **three** native binaries from independently archived S000 source, verifies patch application/reversal, pinned network and perft4 splits. 07/08 and all matched controls use the CONTROL binary. The tournament dispatches separate policies, records their hashes, and plays each opponent independently, paired by opening and reversed colors.

## Build and run (Windows PowerShell)

From the repository:

    git fetch origin
    git switch Stockfish2LOBE
    git pull --ff-only
    $net = (Get-ChildItem -Path . -Filter "nn-1a298aa575a0.nnue" -Recurse -File | Select-Object -First 1).FullName
    $build = Join-Path $env:TEMP ("SCP-QUARTET-build-" + (Get-Date -Format yyyyMMdd-HHmmss))
    py -3 -u Stockfish2LOBE/experiments/SCP-QUARTET/build.py --net "$net" --out "$build" --make "C:/msys64/usr/bin/make.exe" --arch native
    py -3 -m pip install python-chess
    py -3 Stockfish2LOBE/experiments/SCP-QUARTET/test_policy.py

Use the same frozen opening-line PGN as RAE-QUARTET, not a complete-game PGN. Start with two pairs per arm/opponent:

    $openings = Read-Host "Path to frozen opening-line PGN"
    $nodesOut = Join-Path $env:TEMP ("SCP-QUARTET-nodes-" + (Get-Date -Format yyyyMMdd-HHmmss))
    py -3 -u Stockfish2LOBE/experiments/SCP-QUARTET/tournament.py --build "$build" --openings "$openings" --out "$nodesOut" --mode nodes --nodes 100000 --pairs 2 --opponents both
    $timeOut = Join-Path $env:TEMP ("SCP-QUARTET-time-" + (Get-Date -Format yyyyMMdd-HHmmss))
    py -3 -u Stockfish2LOBE/experiments/SCP-QUARTET/tournament.py --build "$build" --openings "$openings" --out "$timeOut" --mode time --ms 200 --pairs 2 --opponents both

Set --pairs 20 for 160 games per budget format against vanilla alone, or 320 with both controls. Two pairs with both controls yield 32 games per format. Use --opponents vanilla or matched to isolate one comparison. All engines use Threads=1, 32 MiB hash by default, same network, fresh processes per game. Opening selection and match schedule are frozen by the recorded seed. Capped games are censored, not scored as draws; complete-pair estimates can be biased by censoring. Twenty pairs are exploratory only.

## Evidence

games.pgn, moves.jsonl (selected and native move, reason, reply gaps, probe PV/depth/scores/bounds, nodes, wall time), manifest.json, summary.json and build logs. Archive output directories after each match. Independent referee and native activation diagnostics remain separate research stages. No claim of competitive strength until measured.

GPL-3.0-or-later Stockfish notices and license remain in the archived source. The current Stockfish2LOBE engine and all RAE files are untouched.

### Arena cohort and concurrency
The match harness also accepts the frozen RAE JSON cohort directly via --openings, and --workers N (default 1). For EPD/FEN roots, PGN SetUp/FEN is recorded; pre-root move and repetition history are unknown, and the first searched ply cannot classify a preceding capture. A four-field EPD starts at halfmove 0, fullmove 1. Native and policy arms receive the same root. Each game has independent UCI processes and separate games/NNNN telemetry and result files, merged by the coordinator on completion. The pilot and full match require distinct new output directories; this harness is not a resumable fastchess runner. Matched and vanilla comparisons remain separate. Native Windows execution of the revised harness is pending.
