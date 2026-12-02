# QUANTUM FOUR — 160-game native tournament

Four independent source variants, not renamings or a single QIMO coefficient sweep:

- **QREL-1**: signed marginal knight relationship ordering, existing native QREL patch.
- **QCOH-1**: bounded central minor-piece coordination residual in static evaluation.
- **QFLOW-1**: history disagreement alters late-move reductions in quiet non-root branches.
- **QWINDOW-1**: score-drift-dependent initial aspiration window, not a reduction or evaluator change.

Each starts from clean pinned SF19 and has exactly one mechanism. No stacking, no other OCTET engine patches, no changed NNUE. The coefficients are frozen hypotheses, not trained or validated strengths.

## PowerShell

From the separate OCTET checkout, after fetching the branch:

```powershell
py -3 -u engines/quantum/tournament/build_four.py --build
py -3 -u engines/quantum/tournament/run_four.py --run
```

The first command builds **five** binaries (four candidates plus matched unmodified Stockfish). It uses local UCRT64 (default C:\msys64\usr\bin\bash.exe), the existing initialized Stockfish repository, and verified full NNUE. Defaults try sibling LOBE's Stockfish checkout, then this checkout. Specify `--upstream`, `--nnue`, `--bash`, or `--out` if different. No manual asset manifest or PGN is needed. Existing successful builds resume; incomplete build directories are retained and require inspection. Build flags and compiler evidence must match. Perft start 1–4, Kiwipete 3, UCI short search and stop smoke are mandatory. Only the single `EvalFile` is configured.

The second command runs all remaining pairs (160 accepted games total). Remove `--run` for a read-only preview. Default paths match the existing LOBE-Arena book and Fastchess layout. Supply extra historical match PGNs with `--exclude-pgn`. E001 and Magnitude historical PGNs are required. Shared fresh exact roots are not proof of opening-lineage independence.

For small resumable batches:

```powershell
py -3 -u engines/quantum/tournament/run_four.py --run --batch-pairs 4 --batch-seconds 240
```

Both controls limit admission, not a hard stop of a game in progress. Each Fastchess process runs **one** reversed-color pair with concurrency two; four variants rotate across each opening. 300s per-pair watchdog; time forfeits are retained as results, unknown abnormal termination/invalid/incomplete PGN blocks advancement. Nonterminal normal manager decisions are separately counted. No automatic retry. Inspect failure evidence before passing `--retry-pair`. Create the empty STOP file in the printed study folder to stop after the current pair. Remove it to resume. Do not change source or assets midway. Do not run other workloads; the shared lock protects cooperating runners, not arbitrary programs.

## Results

Live W/D/L, score, descriptive Elo and time losses **per variant** after every accepted pair. Full reports include color totals, pentanomial, descriptive pair bootstrap, individual opening scores and common-opening score differences, all against Stockfish. Four separate PGNs and reports, raw attempt logs and cumulative ZIP snapshots. Exactly 20 accepted opening pairs per variant. No D30 is launched by this tournament; analyze completed games separately later. No automatic model changes or winner promotion. Forty games per candidate are a screen, not a conclusive strength claim. No tests have been executed for this launcher; native build/smoke and Fastchess runtime compatibility need local verification.

## Bookkeeping smoke tests (no searches)

```powershell
py -3 -m unittest discover -s engines/quantum/tournament -p test_run_four.py
```

Synthetic fixtures verify reversed colors, PGN rejection, separate reports, frozen schedule and the single-network command. These tests are included but have not been executed in the local Windows environment.

## Live startup feedback

The runner now prints immediately, reports each validation/PGN scan stage, reports actual book lines and unique eligible roots while selecting openings, and emits ten-second heartbeats during startup, silent Fastchess periods and archive writing. Heartbeats indicate the host runner is waiting; they do not assert the engine is healthy or predict completion. Existing successful native builds are reusable unchanged. A previous source-pinned tournament plan cannot be resumed with the modified runner; retain the old commit for that study or explicitly select a new output folder. Never update an active checkout or delete a live lock. If no plan has yet been written, the default output can be used after stopping the old process.
