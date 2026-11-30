# E020 quick start

See [SPEC.md](SPEC.md) for isolated builds and test policy. The C++ header and truth table were compiled and executed with g++ C++17 in the assistant's local environment; 28 combinations passed. The full engine and Python comparison runner have not been executed here.

After building A and E with matched flags, from PowerShell at LOBE root (install python-chess using the existing forensics requirements if needed):
```powershell
python research/engine/benchmarks/compare_variants.py --baseline C:/Users/walte/chessprogram/LOBE-Arena/stockfish-e000.exe --candidate E-qimo=research/engine/results/e020-E-qimo/src/stockfish.exe --limit 10 --out research/engine/results/e020-smoke.jsonl
```
Confirm A was compiled with the same flags as E; do not substitute the Linux E010 results. This smoke skips referee grading. Add --reference-nodes 2000000 and use a new output filename to grade; deepen uncertain cases selectively. Repeat --candidate for additional builds. The existing benchmark runner is reused, not replaced. No Elo claim.
