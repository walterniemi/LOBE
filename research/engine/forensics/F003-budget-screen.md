# F003 bounded discovery screen

Run analyze_search_metrics.py from LOBE root using the existing Python environment with python-chess==1.999.

PowerShell:

    python research/engine/forensics/analyze_search_metrics.py `
      --frozen-a ../LOBE-Arena/stockfish-e000.exe `
      --frozen-f ../LOBE-Arena/lobe-magnitude.exe `
      --diag-a research/engine/results/f003-efficiency-A/src/stockfish.exe `
      --diag-f research/engine/results/f003-efficiency-F/src/stockfish.exe `
      --out research/engine/results/f003-budget-screen.jsonl

Optional --gate-only stops after the two equivalence comparisons. Always choose a new output filename for reruns. Output is incrementally flushed, so a failed gate or interrupted screen remains available for inspection.

First compare A release vs A diagnostic and F release vs F diagnostic at 100K nodes on CF001 using the full archived root and history. Compare all scored single-PV UCI events (depth, seldepth, node count, scores, bounds and PV, excluding timing/NPS), bestmove, ponder and final reported nodes. Halt before screening if either differs. A pass establishes agreement only for that request, not general equivalence.

Screen the first ten existing discovery positions (not independent holdout) at 50K/100K/250K/500K nodes. Reuse the two diagnostic gate results at CF001/100K; 80 diagnostic searches and two frozen searches in total, nominal 18.2M nodes. One thread, 32 MiB hash, fresh game token per search; alternating engine order by position. Save binary and corpus hashes, complete scored trajectories, counters, per-position F-minus-A differences and median differences by budget. Undefined ratios stay null; do not treat zero denominator as zero efficiency. Positive deltas are not universally desirable. No p-values over correlated search events and no referee, Elo or time-based performance claims.

Parser and summary tested in the sandbox on the two original CF001 telemetry lines; four rejection cases (duplicate, missing field, wrong thread count, impossible counter) passed. Python syntax compilation passed. Native engine integration has not been executed here (no python-chess or Windows binaries). First run on user's laptop is the integration test. No new C++ changes, no coefficient changes.
