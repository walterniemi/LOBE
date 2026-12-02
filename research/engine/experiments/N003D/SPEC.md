# N003-D selective verification

Development only. Exact completed N003-C archive
n003c-20261201T213744223335Z.zip, SHA-256 pinned in protocol.py.
Inventory: 43 unique root/move-pair identities compared within at least
one original arm; excludes nine additional cross-arm-only comparisons.
All 16 provisional pairs plus six unresolved pairs. Seed 20261201:
sample six of 11 unresolved roots without replacement, then one of
each selected root's unresolved pairs uniformly. Store inclusion
probability (6/11)/root-pair-count. No deep result affects selection.
Provisional priority: smaller supported lower gap first, round robin
across roots. Alternate provisional and audit pairs; deduplicate shared
root/move grades. 22 selected pairs, 35 distinct moves.

Run from original research checkout with no other engine jobs active:

    py -3 -m unittest discover -s research/engine/experiments/N003D -p test_protocol.py
    py -3 -u research/engine/experiments/N003D/run_n003d.py
    py -3 -u research/engine/experiments/N003D/run_n003d.py --stage cheap
    py -3 -u research/engine/experiments/N003D/run_n003d.py --stage deep --max-new 4

The default archive path is the completed ZIP in ../LOBE-Arena/runs.
Override --archive only to locate the exact same bytes. Preview is read
only, no engine starts. Cheap: 1M forced nodes per target, 1 thread,
32 MiB hash, up to 35 searches, 36M invocation allocation (1M slack).
Deep: frozen D30 reference, 4 threads, 512 MiB, 50M cap per move,
four new moves by default, 200M nominal allocation. Reserve full cap
before a search; actual UCI overshoot is charged. Rerun cheap if needed.
Deep requires all cheap targets completed. Deep order is frozen before
cheap results, not adaptive; this creates a complete reference vault for
later offline policy replay. Inspect first deep batch before continuing.
The full 35-move deep study could require up to 1.75B nominal nodes;
do not run it automatically. No reruns of completed moves, no engine
builds or downloads. Each completed search saved atomically; optional
--stop-file checked between searches. Cumulative ZIP in Arena/runs.
Keep the same implementation/checkouts while resuming.

Qualification: same direction and >=25cp at exact, aligned D26/D28/D30
forced checkpoints. Missing, mate, bounds and unstable margins are not
qualified; no production labels. Report confirmed/reversed/unresolved/
pending, missed provisional preferences in audit, distinct roots and
actual nodes. Weighted audit sample bounds distinguish missing/bounded
from complete but unstable comparisons; not a population CI. Small
lower-bound gap does not prove hard-negative status. Correctability
requires future matched interventions and native telemetry.

When the complete reference vault exists, --stage replay --node-budget
200000000 compares random pair priority, frozen gap/root-balanced
priority and cheap-confirmation priority. All share the frozen selected
pair frame; adaptive charges all 1M prerequisite nodes, actual deep
cost is revealed only after purchasing a move, and shared grades are
paid once. This is illustrative development replay, not a calibrated
acquisition model or an independent validation. No N004 fitting or
POL modifications. Root/game dependence must be preserved downstream.
