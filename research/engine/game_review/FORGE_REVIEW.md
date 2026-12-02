# Existing FORGE game review (offline)

Review already accepted original Forge pair receipts. No new games,
opening selection, competing builds, or CPU contention probe required.
Separate output directory, pinned original stock E000 full-network
referee, D15 MultiPV2 and D20 Great checks through shared review workers.
Existing pair PGN and acceptance checks reused; game index preserved in
each job. No edits to original tournament or NNUE files. Six reviewers
by default, one thread each. Offline only: stop all chess workloads
before running. Six workers refill independently; each batch is resumable
and the soft deadline is checked between searches. Ctrl+C writes STOP;
use --resume-stop to clear it under the Arena lock. Requires Python chess, Node.js, original
Stockfish19 executable and full network, and LobbyChess JS dependencies.

From LOBE-SANI-ARENA checkout:

    py -3 -m unittest discover -s research/engine/game_review -p test_review_forge.py
    py -3 -u research/engine/game_review/review_forge.py
    py -3 -u research/engine/game_review/review_forge.py --run --workers 6 --batch-seconds 240

Preview verifies inputs and parses accepted receipts, no engine search.
Default study ../LOBE-Arena/forge-tournament-study-v1; default review
output ../LOBE-Arena/forge-existing-review-v1. Override --study,
--referee, --network or --chess-js if moved. Do not share output with
another review profile. New accepted games can be reviewed in later
offline sessions while preserving old review checkpoints. Cumulative
ZIP in ../LOBE-Arena/runs. Review labels remain diagnostic, not training
acceptance or causal evidence. Three local game-mapping tests, no
native Windows or Node integration test executed in this environment.

## Spectator UI
The default display shows accepted game results, six review slots, D15/D20
progress, finished-review counts and paired rating differences. Offline
review does not play new games. Raw evaluator messages go to
review-console.log; review-live.json is a display snapshot. --plain restores
raw output. For an existing review session, --resume-dashboard-upgrade
allows only a review-runner source change while retaining its frozen
scientific session and checkpoints. New UI provenance is recorded separately.
Three local dashboard tests use synthetic events; Windows integration is
not yet exercised. VT console updates once per second; plain redirected
output reports every ten seconds.

## Games first, review budget second
For gameplay use the FORGE runner in the same checkout:

    py -3 -u research/engine/experiments/N004/run_forge_tournament.py --run --workers 6 --resume-scheduler-upgrade

This runs only chess games, with the spectator dashboard. It resumes the
original 120-game study (40 per challenger) and does not invoke review.
No automatic evaluation tail. No inherited build/probe dependency.
The separate offline review command now caps distinct started games at
four per variant (12 total), including prior completed or partial
reviews. Additional games do not automatically expand the review sample.
If already satisfied, no evaluator is launched. New selections prefer
losses, balance colors within each result class, and omit time forfeits.
Increase --review-per-variant only intentionally. Existing historical
reviews are preserved. --resume-dashboard-upgrade allows the runner-only
budget change without changing the frozen referee session.

## Direct PowerShell only — no batch launcher
Use a detached checkout of the verified Arena revision. Never merge unrelated
histories, force-reset, or overwrite another worktree. Stop active jobs first.
From the checkout, gameplay is the first task:

    py -3 -u research/engine/experiments/N004/run_forge_tournament.py --resume-only --workers 6 --resume-scheduler-upgrade
    py -3 -u research/engine/experiments/N004/run_forge_tournament.py --run --resume-only --workers 6 --resume-scheduler-upgrade --resume-stop

The first command is read-only. --resume-only refuses to create a new opening
cohort. The second resumes the existing tournament with six game slots.
No offline review starts automatically. The match dashboard remains default.
Optional --live-uci enables experimental move/score/clock logging, potentially
changing timing; omit for the same timing conditions as the default run.

After gameplay ends, review only when explicitly requested:

    py -3 -u research/engine/game_review/review_forge.py --review-per-variant 4
    py -3 -u research/engine/game_review/review_forge.py --run --workers 6 --batch-seconds 240 --review-per-variant 4 --resume-dashboard-upgrade --resume-stop

Review defaults resolve the pinned referee from an existing session or the
original checkout, never require a rebuild. Existing manifests are retained.
The cap is explicit and review slots refill independently. Four new scheduler
unit tests passed; Windows integration has not been executed here.
