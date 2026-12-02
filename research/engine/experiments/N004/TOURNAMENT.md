# THE FORGE — Tournament I (six-slot scheduler)

120 games: 40 each for VALUE, RANK, CORRECTIVE against original N0.
Identical pinned engine, networks, 20 shared openings, reversed colors,
10+0.1, one thread and 32 MiB per engine. Six simultaneous games by
default: three independent two-game Fastchess processes, each playing
one opening pair. --workers 2,4,6,8 sets total game slots, not threads.

## Windows PowerShell from the existing LOBE-FORGE worktree

Stop the prior runner at a pair boundary using its STOP file, then wait
until it exits before updating. Do not pull during live games.

    git pull --ff-only origin research/forge-tournament
    py -3 -m unittest discover -s research/engine/experiments/N004 -p test_forge_scheduler.py
    py -3 -u research/engine/experiments/N004/run_forge_tournament.py --run --workers 6 --resume-scheduler-upgrade

Remove the STOP file only after the previous session has exited.
If a previous pair was interrupted, inspect its attempt log and add
--retry-pair only if retrying that unaccepted pair is appropriate.

The explicit scheduler migration retains the original plan and accepted
receipts; only runner/scheduler source provenance may differ. All other
frozen inputs (including the engine, NNUE, book, Fastchess, environment,
time control and per-pair concurrency) must match. Old plan bytes are
not rewritten. Sessions and attempts record scheduler slots. Reports
separate scores by scheduler slots; pooled scores mix resource conditions,
so use caution when comparing old two-slot and new six-slot outcomes.
For a clean uniform-concurrency experiment, choose a fresh --out folder.

Inputs verified once per invocation, not each pair. Do not mutate assets
during the run. Cached opening cohort reused; new cohorts use seeded raw
line sampling with only sampled chess positions parsed. New cohort
exclusion searches are limited to our own historical archives.
Checkpoints validated once at startup and final archive; each pair is
validated on completion, with aggregate writes serialized in the main
thread. Separate Fastchess logs and PGN files per attempt. Live console
output is tagged by variant and round; no graphical board guarantee.
Ctrl+C or STOP stops admission, drains in-flight pairs, and archives
completed work. --batch-pairs limits admissions, --batch-seconds gives
a soft admission deadline. No other engine workload should run concurrently.

Native Windows Fastchess integration requires execution on the user's
machine. No new training, teacher search, or promotion.
