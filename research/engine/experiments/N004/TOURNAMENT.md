# THE FORGE — Tournament I
120 games: 40 each for VALUE, RANK, CORRECTIVE against original N0.
Exactly the four networks in the 20261202T014621276005Z Forge export,
with pinned hashes and a single identical frozen executable. No new
training or teacher searches. The three challengers share the same 20
opening positions, reversed colors. 10+0.1, one thread and 32 MiB hash
per engine, two simultaneous games. No automatic promotion.

## Windows PowerShell, from LOBE-FORGE
    py -3 -u research/engine/experiments/N004/run_forge_tournament.py
    py -3 -u research/engine/experiments/N004/run_forge_tournament.py --run

First line is a read-only preview. The second runs all remaining pairs.
Default paths match the supplied Forge export and existing Arena.
If assets moved use --forge PATH --engine PATH --fastchess PATH --book PATH.
Use --batch-pairs 4 --batch-seconds 240 for short resumable batches;
deadline limits new pair admission, not running games. STOP file
between pairs. --retry-pair only after inspecting failed attempt.
Do not launch during another research workload.

Live feedback: startup hashes, book scans, opening, Fastchess game
output, ten-second heartbeats while waiting, per-game outcomes, pair
progress, W/D/L, score, descriptive Elo, time forfeits, cumulative PGN
and ZIP. No live graphical board or every-move guarantee from Fastchess.
Archive emitted at batch end including failed attempts and accepted
pair evidence. No estimated finish time. Resume same frozen command.
Existing E001 and Magnitude PGNs are required to exclude historical
roots; training root histories and candidate boards excluded. This does
not prove opening-family independence. No D30 or validation matches.

Adapted from the existing QUANTUM FOUR tournament runner, with per-engine
EvalFile, pinned Forge hashes and 60 pairs. Source commit, executable,
network, book, Fastchess and training bytes verified on startup. Windows
Fastchess runtime has not been tested in this environment. 40 games per
challenger are exploratory. No claim of playing-strength improvement
until actual results. Do not change assets or source mid-study.

## Fast opening selection
The runner counts raw lines in binary chunks, collects at most 2,048 seeded
sample lines for the normal 20-opening run, then parses only until 20 unused,
legal, nonterminal, distinct opening roots are selected. No full-book chess
parsing or giant unique-root dictionary. Selection is uniform over raw lines,
not unique roots. The full book hash is still checked. A frozen plan is reused
on subsequent invocations. If a plan already exists from the older revision,
retain its old checkout or use a new study directory; do not silently change it.
