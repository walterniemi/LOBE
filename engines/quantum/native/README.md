# QREL-1

A signed nonlinear change in fork, pawn-support and enemy-pawn-contest relationships on normal quiet knight moves. Uses existing threat mask and own pawn attacks. No pawn-push QIMO bonus. TT/capture/evasion stages and NNUE unchanged. Geometric fork proxy includes king/rook/queen; pins and tactical safety are not solved by the proxy.

Independent complete patch against clean Stockfish edb0d9db6731067ec50ce619ff372b463bc4dd5d; do not stack onto legacy E020 or other engine patches. See [common construction](../../native/README.md). Native UCI interface; no external move selector. First establish source/compile/perft/stop correctness and actual activation before a short match against stock Stockfish. No PGN input required to build. No strength claim.
