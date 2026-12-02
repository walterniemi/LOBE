# E017 / F003 — trajectory and decision-quality follow-up

Scope: preserve the entire proposed research sequence, not execute it all automatically. No C++ changes. A/F remain frozen. Existing 10-position screen defaults retained; new optional --limit N --budgets ... --gate-all checks every selected root at 100K, before screening. --gate-only stops after equivalence. Existing grade runner accepts old and configurable complete screen grids.

## Next: offline analysis (no engine searches)

PowerShell from LOBE root:

    python research/engine/forensics/test_grade_search_metrics.py
    python research/engine/forensics/test_search_trajectory.py
    python research/engine/forensics/analyze_search_trajectory.py `
      --screen research/engine/results/f003-budget-screen.jsonl `
      --grades research/engine/results/f003-decision-quality.jsonl `
      --out research/engine/results/f003-trajectories.jsonl

Report all UCI observations and a separate view excluding upper/lower bound reports. Neither view proves completed-iteration status. Same-node reports keep last eligible event. Clip reports to nominal node budget; terminal bestmove saved separately and not backfilled. Node-weighted retention after first observed preferred move, regression/recovery, transitions and interval regret relative to the best among observed candidates (not game-theoretic optimum). A preferred candidate must be supported against every observed candidate at the same referee cap; missing scores or unresolved bounds can prevent identification. Before first report unknown; missing current/rival grades and infinite upper endpoints remain explicit, with coverage. Full-budget lower bound assumes nonnegative unknown regret; upper unavailable unless entire interval covered with finite bounds. Observed-window lower bound includes unknown regret as zero, not an exact estimate. A report is carried forward only as an observation proxy, not hidden engine state. No event-level inference.

## Optional deeper grading / cache

Plan first, then remove --plan-only and add unique --out path to execute:

    python research/engine/forensics/extend_search_grades.py `
      --screen research/engine/results/f003-budget-screen.jsonl `
      --grades research/engine/results/f003-decision-quality.jsonl `
      --referee ../LOBE-Arena/stockfish-e000.exe `
      --mode unresolved --nodes 10000000 --plan-only

Current archive yields five distinct unresolved position-move searches (black-attack three, ordinary-11 two). Keep 10M grades separate; do not compare them to 2M scores. For intermediate grades use --mode trajectory --nodes 2000000 --position ordinary-9 (repeat --position or omit for all), reuse original 2M grades. --cache accepts additional compatible target-cap grade archives, including flushed partial outputs. --max-new-searches defaults 20; change only deliberately. No auto escalation. Grade archives must match screen SHA, referee SHA, settings, node cap, exact replay rows; conflicting cache entries rejected. Re-run trajectory analyzer with --grades original.jsonl extra.jsonl at same cap. At 10M only use 10M archives and --grade-nodes 10000000. Unresolved verdicts may persist.

## Independent tests and competition

Prepare fresh game-derived replay JSONL with id, root_fen, history, fen and provenance. validate_holdout.py --candidate PATH --exclude-jsonl PATH [repeat for every prior position corpus] --exclude-epd PATH [repeat for all previously used opening sets] --out PATH checks exact normalized root/final overlap and duplicate IDs. It cannot certify source independence; separately exclude all discovery source games/opening families, record selection protocol and provenance before evaluation. No new data generated here. Start with a small holdout; use --gate-all and explicit --limit/--budgets; preserve hashes. Report positions as clustered repeated budgets, no event-level p-values. Balanced/tactical/ordinary categories and prespecified endpoints. Fresh paired-opening competition remains separate; use existing paired_statistics.py and freeze_experiment.py with a prespecified sample/stopping protocol and new opening roots. No coefficient tuning on holdout.

## Conditional hypotheses, not implementation commitments

Discovery latency, recovery latency, retention, downstream leverage, node-weighted regret; test whether the ordinary-9 pattern replicates and whether any apparent gain survives common-referee and competitive tests. Depth/node-type stratification, asymmetric coefficients, adaptive verification/retention, E025 warm memory, and E017 180ms prediction remain separate gated experiments. No new IDs or C++ changes in this commit. Do not infer strength or quantum advantage from telemetry. Unit tests supplied, not yet executed against native engines here.
