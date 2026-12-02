# KCHECK-1

Allocate one additional ply to the first eligible reduced root quiet check from iteration six onward. One intervention per root search; reset at iterative deepening start. One thread, MultiPV1, no forced search/depth/mate/ponder/tablebase, fixed nodes or time supported. Existing stop logic remains authoritative. Not E018 displaced-leader logic; no historical leader gate. No ordering or evaluation changes.

Independent complete patch against clean Stockfish edb0d9db6731067ec50ce619ff372b463bc4dd5d; do not stack onto legacy E020 or other engine patches. See [common construction](../../native/README.md). Native UCI interface; no external move selector. First establish source/compile/perft/stop correctness and actual activation before a short match against stock Stockfish. No PGN input required to build. No strength claim.
