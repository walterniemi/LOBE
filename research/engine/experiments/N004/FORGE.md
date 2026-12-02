# N004 Forge — three playable experimental networks

Use existing development records, not another teacher search.
Two exact archive hashes pinned: completed N004 diagnostic and final N002
study including guarded-model results. N002 train partition only. All
historical diagnostic positions are development; exclude N002 holdout
games and candidate boards. Actual offline intake: 71 roots, 85 distinct
value targets, 21 eligible stable preferences; two archived pairs with
known inferior sampled final selections. No independent generalization
or strength inference. Native original network is not modified.

Three matched arms using the existing N004 1024 output-weight optimizer:
V: value; R: value plus uniform ranking; C: value plus error-focused
ranking. C assigns weight 4 rather than 1 to a qualified pair if the
native original static preference is tied or inverted, or if an archived
student final choice at one of 25/50/100/200K is the qualified inferior
sibling. A third move does not establish an error. This is an exploratory
fixed heuristic, not a calibrated consequence score or measured efficiency.
Reuse the optimizer's weighted rank slot; its original inactive efficiency
objective is not claimed. Same root balancing, initialization, 64 updates,
.08 learning rate, 50cp temperature, integer-forward proxy, .01 drift
regularization and max 4 integer weight changes. Within-search and
between-search drift retained as diagnostics, not calibrated weights.
Exact D30 scores are provisional development regression targets.

From original research checkout, after other engine jobs finish:

    py -3 -u research/engine/experiments/N004/run_forge.py --run

Both archives must be in ../LOBE-Arena/runs (or --archives directory);
exact binary/network resolved as in student diagnostic, no builds/downloads.
Original native parity and all exports checked on training boards; only
output-weight bytes may change. New files in unique timestamped directory
../LOBE-Arena/n004-forge/<timestamp>. Original executable and all old nets
untouched. Use engines.json as a reference to register the same UCI
executable with a distinct EvalFile path per model in your chess GUI.
The manifest is not a GUI-specific import format. Four NNUE files include
unchanged N0. Duplicate exported hashes are flagged, not distinct engines.
Final ZIP in ../LOBE-Arena/runs/n004-forge-*.zip. Development metrics
are in-sample. No competitive games started or claimed. If a native parity
gate fails, stop; incomplete output directories are not approved exports.
A new invocation starts a new output directory. No changes to other branches.
