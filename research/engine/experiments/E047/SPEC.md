# E047 — Magnitude-P

Only change the quiet NORMAL pawn promotion-ordering feature to a seventh-rank
destination with an empty forward promotion square. Both 384 weights and the
major-piece attack feature are unchanged. The candidate contains no E018 patch.
Frozen Magnitude is the opponent (not Stockfish 19). 50 new exact roots, both
colors, 100K nodes, Threads=1, Hash=32, four workers. First batch is four games (two openings);
later batches admit up to 40 games and stop cooperatively at five minutes.
Initial build has its own 10-minute watchdog and streams compiler output;
Q is for gameplay, Ctrl+C for compilation. Prior E018 roots excluded. Live
move journals, atomic completed-game records and cumulative archive reuse
the existing E018 match loop; E047 has separate plan/output paths.

Future independent technique: suppress the major-piece attack bonus if the
destination is attacked by an opposing pawn (same pawn attack mask from the
destination). Test as an independent A-only change and P+A combination after
the P-only result, not in this trial. Pawn-capture risk is not a full SEE test.
Windows end-to-end execution requires local validation. No strength claim.
