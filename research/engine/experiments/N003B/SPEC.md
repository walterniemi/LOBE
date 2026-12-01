# N003-B — offline bound-aware ranking and knowledge yield

Research only. The N003 frozen protocol, live results, automation and engines
are unchanged. Input is an orderly cumulative N003 ZIP snapshot, not live
study files. Do not combine cumulative archives as independent data.

Use the same static-compatible sibling pairs and the same 25cp minimum
separation for both comparisons. An aligned finite CP report is a point if
unbounded, [cp,+infinity) if lowerbound, and (-infinity,cp] if upperbound.
Missing, mate, dual-bound and overlapping reports abstain. Compare intervals
by minimum separation. These are reported search intervals, not certified
minimax bounds. Do not turn bounded scores into numerical value targets.
The audit reference follows N003: both forced siblings have CP status at
26/28/30 and the same direction with separation >=25cp at all three depths.
Report coverage, contradictions, abstentions, direction accuracy on qualified
pairs, and specifically the incremental bound-derived subset. Unknown audit
evidence remains unknown. Adjacent-tier agreement is descriptive, not a
validated acceptance rule. Repeated tiers and sibling pairs are dependent.

Count numerical estimates separately from distinct root/move children and
normalized board keys (first four FEN fields, diagnostic only, no merging).
Record total recorded search nodes, including deep audits. No training,
engine launches, acceptance threshold or automatic promotion.

Run from repository root after pulling when the active experiment has stopped:
    py -3 -m unittest discover -s research/engine/experiments/N003B -p test_audit.py
    py -3 research/engine/experiments/N003B/audit.py --archive PATH_TO_N003_ZIP --out PATH_TO_NEW_REPORT.json

Or use the existing generic command runner with an explicit archive and
output arguments (use {run_dir} for the output path). Do not run competing
engine jobs. Offline analysis has no engine resource requirements. The ZIP
CRC, manifest links and cached group identities are checked; source PGN and
native legality are not independently verified here.

First smoke test: five-root uploaded snapshot, 67,635,886 recorded nodes,
seven distinct static-compatible children, twelve provisional CP estimates.
At 200K, same-gap exact-only yields one preference and interval-aware yields
three; at 1M one versus two. None has a qualified deep reference. Four
synthetic tests passed locally. This is coverage evidence, not accuracy.

Next separately designed tests: N003-C alternative nomination at 10/25/50K
on fresh frozen roots; N003-D teacher acceptance-policy replay and independent
validation; E049 paired equal-time M448 confirmation. No change to the active
N003 design. Automation infrastructure is a transport layer, not a source
of scientific criteria.
