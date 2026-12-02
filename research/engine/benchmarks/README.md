# F002 — Short budget benchmark
Seed EPD contains only CF001; not a general strength suite. Re2 is a provisional deep reference preference. Full-history JSONL from F001 is preferred. Install python-chess in a virtual environment. From LOBE root:
```powershell
python research/engine/forensics/pgn_analyzer.py research/engine/evidence/E001-control.pgn --out research/engine/results/positions.jsonl
python research/engine/benchmarks/benchmark_runner.py --engine C:/Users/walte/chessprogram/LOBE-Arena/stockfish-e000.exe --positions research/engine/results/positions.jsonl --limit 10 --nodes 100000 --out research/engine/results/f002.jsonl
```
Runner supports --movetime-ms instead of --nodes, and --reference-nodes for optional unrestricted/forced deep searches. It records raw score orientation, mate separately, actual nodes, depth, time and PV; no automatic Elo claim. Default selection is discovery-only, not a holdout. Compare using identical input and options. New output must not overwrite existing run. Run from a quiet machine. Native short-budget results are in the E010 discovery report.

## Frozen referee and search trajectories

Use `--reference-engine PATH --reference-nodes N` for a candidate. The runner starts the referee separately, records both binary hashes, resets search state and evaluates the chosen move and the referee's preferred move under equal forced-root budgets. Positive `reference_loss_cp` favors the referee move. Negative values expose finite-search disagreement. Mates, missing scores and bounds have a null CP difference. For existing baseline-only commands, omitting the reference executable still runs a fresh process of the same binary and marks `reference_explicit=false`.

`--iterations` records shallow scored UCI messages with their own PV and bound flags. The reported best move is associated with its latest matching scored line. Missing PV evidence yields null score. Final nodes and time describe the whole search. The [E010 runner](compare_e010.py) shares forced-root results across the three builds. See [reproduction and corpus](../experiments/E010/SPEC.md).
