# N004 student diagnostic — development only

Run in the original LOBE neural research checkout after all timed engine jobs have stopped.

    py -3 -m unittest discover -s research/engine/experiments/N004 -p test_diagnostic.py
    py -3 -u research/engine/experiments/N004/run_student_diagnostic.py
    py -3 -u research/engine/experiments/N004/run_student_diagnostic.py --run

The first command tests abstention, consequence weights, exact checkpoint
validation and empty summaries. The second checks five pinned ZIPs in
../LOBE-Arena/runs, performs no engine work, and should report 43 roots,
91 candidate records, 47 unique eligible value targets and 16 stable
pair directions. --archives accepts a directory with the same five names
and exact bytes. --small and --small-net may locate the exact frozen N002
assets. No download, rebuild, teacher search or network changes.

The live stage uses the frozen SmallNet engine and original P_hm network,
one thread, 32 MiB, four separate cold searches per root at 25K, 50K, 100K
and 200K nominal nodes (172 searches, 16.125M nominal nodes total).
Native static evaluations for eligible distinct children must exactly
match Python inference in raw internal units; feature and native score
records are retained for future dataset construction. Legal history replay
and child status must match the historical records. Teacher value targets
are parent-side deep-search estimates, not ground-truth static scores.

Primary teacher reports are N003-D and fixed 30M ACQ arms; alternatives
are diagnostics, not cherry-picked training labels. Independent 30M
checkpoint records are identified by actual attempts, with nested audit
prefixes counted once. Drift and cross-attempt range remain unknown if
insufficient observations. Duplicate child boards are excluded from static
features; roots and games remain separate.

Pair-specific consequence proxy: C is the maximum sampled nominal
budget selecting the qualified inferior sibling (zero when every sampled
choice is preferred). The weight is 1 + log2(1+C/25000)*min(1,abs(D30 gap)/100).
If any budget chooses a third move, the weight is unknown, even if a
different budget selected the inferior sibling. Do not call an ungraded
third move a mistake. Neither C nor the weight measures actual wasted
nodes or global regret. All historical roots are development-only, not an
independent holdout. No automatic acceptance, training, export, or fit.

Completed root records are saved atomically under results/n004-diagnostic-v1.
The runner resumes completed root groups; --roots limits new roots and
--stop-file is checked between groups. Interrupted unfinished work may
be repeated. Final cumulative ZIP n004-diagnostic-*.zip is saved under
LOBE-Arena/runs. Use the final complete archive before deciding whether
there are sufficient matched ranking/consequence labels for an exploratory
fit. No other research branch, production code, or engine is modified.
