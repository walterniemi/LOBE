# F002 — Short budget benchmark
Seed EPD contains only CF001; not a general strength suite. Re2 is a provisional deep reference preference. Full-history JSONL from F001 is preferred. Install python-chess in a virtual environment. From LOBE root:
```powershell
python research/engine/forensics/pgn_analyzer.py research/engine/evidence/E001-control.pgn --out research/engine/results/positions.jsonl
python research/engine/benchmarks/benchmark_runner.py --engine C:/Users/walte/chessprogram/LOBE-Arena/stockfish-e000.exe --positions research/engine/results/positions.jsonl --limit 10 --nodes 100000 --out research/engine/results/f002.jsonl
```
Runner supports --movetime-ms instead of --nodes, and --reference-nodes for optional unrestricted/forced deep searches. It records raw score orientation, mate separately, actual nodes, depth, time and PV; no automatic Elo claim. Default selection is discovery-only, not a holdout. Compare using identical input and options. New output must not overwrite existing run. Run from a quiet machine. Local real engine execution and dependency installation pending.
