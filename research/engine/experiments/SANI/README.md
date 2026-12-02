# SANI sidecar: N010, E050, N011

Independent research branch. No changes to active N003/N004, upstream gitlink,
existing models, production or main. No automatic expensive execution.
All new experiments are opt-in. Work in a separate checkout; do not run native
engine jobs while calibration or timing benchmarks are active.

## Quick start (PowerShell)

From LOBE repository root, after the current active job completes, or in a
separate worktree (copy the ZIP; point to exact original assets when required):

    $D = "research/engine/experiments/SANI"
    py -3 -m unittest discover -s $D -p test_sidecar.py
    $ZIP = "PATH_TO_COMPLETED_N003_ZIP"
    $OUT = "research/engine/results/sani-n010"
    py -3 -u "$D/n010.py" --archive $ZIP --out $OUT

Use a completed immutable N003 ZIP, not the live study folder. The planner
checks the ZIP CRC, manifest/corpus hashes, frozen asset identities and
root/group identity. It does not authenticate the original search process.
New ZIP means new output folder. N010 plans without launching any engine.

## N010 — tactical continuation learning

Recover positions currently discarded because the immediate child is in check.
Replay the forced PV (D30 if qualified, otherwise highest available cheap tier),
look at most six plies ahead for the first nonterminal, noncheck position whose
next recorded PV move is quiet. This is a heuristic, not a guarantee of tactical
quiescence. Do not use the root's teacher score as the leaf target. Deduplicate
against the entire N003 root corpus and other nominated leaves by exact board
key; preserve source game, full available history, root/move, PV and parity.
No label is assigned by the offline planner. All are observed-development data.

To independently label a small batch, explicitly supply the same four frozen
asset paths from N003 (the launcher printed the smallnet path):

    $FULL = "../LOBE-Arena/stockfish-e000.exe"
    $FNET = "research/engine/upstream/stockfish/src/nn-1a298aa575a0.nnue"
    $SMALL = "PATH_TO_ORIGINAL_SMALLNET_EXE"
    $SNET = "PATH_TO_ORIGINAL_SMALLNET_NNUE"
    py -3 -u "$D/n010.py" --archive $ZIP --out $OUT --label --max-new 4 --full $FULL --full-net $FNET --small $SMALL --small-net $SNET

Each leaf gets two independent 200K/1M searches and native/Python parity.
Provisional CP accepted only when both aligned unbounded scores exist and differ
by <=50cp. This rule is an uncalibrated pilot assumption. Scores explicitly
use leaf STM; a parent-perspective conversion is recorded for diagnostics only.
Cost nominal 1.2M nodes per leaf plus static overhead; not a wall-time cap.
Resume by repeating identical arguments. No model export/training yet.

## E050 — opportunity detection

Test whether a previously leading move displaced at 25K deserves a small
additional allocation. Three policies share a nominal 100K node budget:

* free: one cold unrestricted 100K search;
* restart: 25K discovery + independent 75K unrestricted search;
* opportunity: 25K discovery + two independent 37.5K forced searches,
  one for the current leader, one for the most recently displaced unbounded
  PV leader. Switch only when both final scores are aligned/unbounded and the
  challenger is >=25cp better; otherwise retain original leader.

No alternative observed: use the restart choice, explicitly reuse its record;
do not pretend this is an independent timed observation. All policy costs include
the discovery search. Physical run shares the pilot; report per-policy costs
separately from teacher costs. Restart arm isolates the interruption/restart
effect; no claim equal nominal nodes means equal wall time. Alternating order
mitigates but does not eliminate timing bias. This is an external root-level
prototype, NOT a native search allocation implementation. A failed comparison
is not proof a branch deserved no additional search.

    py -3 -u "$D/e050.py" --archive $ZIP --out research/engine/results/sani-e050

This only previews the observed-development cohort. Run at most four new roots:

    py -3 -u "$D/e050.py" --archive $ZIP --out research/engine/results/sani-e050 --run --max-new 4 --full $FULL --full-net $FNET --small $SMALL --small-net $SNET

Add --grade on the FIRST run only if provisional independent teacher ranking
is wanted: free 1M plus 200K and 1M forced for every distinct chosen/reference
move. Report identical moves, directionally stable differences >=25cp and
unknowns. Archived qualified D30 grades are recorded separately when available;
not automatically used to impute missing candidates. To evaluate a different
corpus, pass --roots FROZEN_FULL_HISTORY.jsonl and a new output folder. Reject
N003 game/exact-root-board overlap; still exclude other observed corpora and
opening families before calling any result independent confirmation. No
automatic D30 audit or tournament. Judge the opportunity-triggered subset and
all roots separately in follow-up; identical decisions on untriggered roots
must not inflate the evidence of gain.

## N011 — representative replay control

n011.py supplies executable game/bucket-balanced replay weights, Huber
preservation loss and gradient on the existing 1024-output-weight sensitivity
matrix, and diagnostics for actual native evaluation drift. A separate
representative training replay cohort must be frozen before fitting. A
disjoint representative evaluation cohort is required for drift measurement.
Use this as an optional later matched ablation, not an extra variable in
the first N004 V/R/E comparison. Original N0 anchoring is not teacher
supervision and cannot certify playing strength. No training launched here.

## Bound-aware learning

N003-B remains assigned to the active calibration workstream; do not
duplicate or change its live schema. Interval-constrained value training can
be considered as a separate experiment after deep-audit calibration.

## Safety of experiment execution

N010/E050 opt-in jobs check common locks and use a dedicated sidecar lock.
Legacy launchers do not all recognize that lock. Run only one native job at a
time, idle machine, normal priority for timing. Results are per-record atomic
JSON checkpoints in user-selected folders; no auto-deployment. The generic
run_batch.py command mode can capture logs, but does not automatically archive
arbitrary tool outputs; ZIP the chosen output folder after completion.
Synthetic tests are included; native execution, actual label yield and
playing-strength changes require local validation.
