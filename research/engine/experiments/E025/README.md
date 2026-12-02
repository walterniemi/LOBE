# E025 quick start (PowerShell)

From LOBE root, pull the research branch only after protecting any local edits. Use the existing python-chess environment (research/engine/forensics/requirements.txt). No C++ build required.

    $R = "research/engine"
    python -m unittest discover -s "$R/forensics" -p "test_warm_memory.py"
    python -m unittest discover -s "$R/benchmarks" -p "test_benchmark_runner.py"

Preview (no engine processes):

    python "$R/benchmarks/warm_memory_runner.py" --baseline "../LOBE-Arena/stockfish-e000.exe" --magnitude "../LOBE-Arena/lobe-magnitude.exe" --nnue "$R/upstream/stockfish/src/nn-1a298aa575a0.nnue" --positions "$R/results/f003-holdout20.jsonl" --plan-only

After reviewing the selected games and approving the bounded workload, execute the same command replacing --plan-only with:

    --out "$R/results/e025-warm-pilot.jsonl"

Default: 10 games, six replies, 200 ms, 40 fixed-node gates + 240 timed searches. Do not run alongside an arena or other engine benchmark. If hashes differ, investigate; only pass --expected-a-sha256 / --expected-f-sha256 for a separately verified frozen matched build. Keep all outputs local under ignored results/.

Analyze and export the exact corpus for F004:

    python "$R/forensics/analyze_warm_memory.py" --screen "$R/results/e025-warm-pilot.jsonl" --positions-out "$R/results/e025-referee-positions.jsonl" --out "$R/results/e025-warm-report.json"

The report contains candidate_plan (position_id and moves). Choose specific comparisons before running the existing deep_referee.py with --positions pointing to e025-referee-positions.jsonl and repeated --candidate POSITION_ID UCI. Use depth 30, max nodes 50000000 and hash 512. No automatic referee execution. Re-run analyzer with one or more --deep-grades paths and a new --out filename (omit --positions-out). Do not mix different referee configurations or regenerate the corpus in a different format.

See SPEC.md. This implementation requires local tests and pilot execution; it has not established a speed or strength gain.
