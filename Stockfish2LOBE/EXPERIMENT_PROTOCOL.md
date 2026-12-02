# Surgical experiment protocol

1. Freeze baseline commit, network hashes, binary hashes, compiler/options, hardware, thread/hash options and opening selection.
2. Document the original equation, dependencies, hypothesis, cost and falsification criteria before modifying one mechanism.
3. Build baseline and candidate identically. Gate on perft, legal UCI moves, mate/draw behavior, deterministic single-thread bench and regression checks; evaluation parity where the change is meant to preserve behavior.
4. Screen with paired openings and reversed colors. Fixed-node tests measure search quality; equal-time tests include per-node cost. Count all probes and verification nodes; preserve crash/cap outcomes separately.
5. Use development roots only for tuning. Freeze independent opening/game families for validation. Use paired pentanomial statistics and predeclared SPRT hypotheses or fixed-sample confidence intervals for competitive confirmation. Exploratory 40-game scores are not proof.
6. Store manifest, raw logs/PGNs, patch, build commands, statistics and limitations. Report null results.
7. Test each promoted modification against current integrated champion and original S000. No automatic integration or expensive runs without owner approval.

Mobile measures: p50/p95 latency, RSS, NPS, thermal throttling and energy where measurable. Neither fixed nodes nor a desktop bench establishes phone latency.
