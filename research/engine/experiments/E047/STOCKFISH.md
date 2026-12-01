# E047-S — Stockfish 19 factorial screen

40 games per configuration (160 total), same 20 fresh opening roots with
colors reversed. Four concurrent games. 100,000 nodes/move, Threads=1,
Hash=32 MiB, identical frozen NNUE. No E018 logic. The frozen Stockfish19
opponent is A internally; the attack-only challenger is named Attack to
avoid identifier collisions.

F0: frozen Magnitude. P: open promotion square. Attack: original promotion
proxy plus a filter on the major-piece attack feature: do not award it if an
opposing pawn occupies a square in the moving pawn's destination attack
mask (equivalently attacks the destination). PA: both changes.
Both coefficients stay 384. This is a pawn-capture risk proxy, not a
complete exchange analysis or legal-capture guarantee.

Menu S builds missing candidates (P reuses the original build cache), runs
perft and fixed-node legality gates, then 8-game pilot. Subsequent batches
admit up to 40 games with existing five-minute cooperative stop. Separate
e047-sf-fixed-match-frozen plan and e047-sf-match-* archives; existing P
direct match remains menu P. No automatic referee. First compilation can
take longer than a match batch, with live compiler log and per-build
10-minute watchdog. Windows execution remains locally unverified.
