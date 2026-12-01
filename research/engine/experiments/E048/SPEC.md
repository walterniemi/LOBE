# E048 — Magnitude intensity sweep

Original E020-F feature definitions unchanged. M320, M448, M512 each change
exactly the weights line of the frozen Magnitude source patch to {k,k,0}.
M384 is the existing frozen Magnitude executable. No E018, feature filters,
NNUE changes, asymmetric weights or automatic referee.

All four policies face frozen Stockfish19: 20 shared fresh exact opening
roots, reversed colors, 40 games each, 160 scheduled. 100K nodes/move,
Threads=1, Hash=32 MiB, four concurrent games, identical frozen NNUE.
Seed 20261207. Exclude known recorded roots and earlier frozen plans.
Selection is deterministic bounded byte-offset sampling, not uniform
unique-position sampling. First batch 8 games, then up to 40 per invocation,
five-minute cooperative match limit excluding compilation and cleanup.
Live console, move journals, atomic completed games and Q/Ctrl+C stop.
Separate e048-fixed-match-frozen and e048-match-* output. Menu I resumes.
Compiler output live; per-build ten-minute watchdog. Perft and legal
fixed-node gates before gameplay. M384 and opponent binaries hash checked.
Primary contrast M448 vs M384 on jointly completed color pairs; secondary
M320 and M512 contrasts; exploratory, no claim of optimal coefficient or
timed Elo. Unscored caps excluded. Follow promising variants with direct
matches and equal-time tests. Windows compilation and gameplay unverified
before user execution.
