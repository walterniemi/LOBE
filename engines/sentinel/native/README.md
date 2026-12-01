# SRISK-1

Add a symmetric, bounded static material-exposure residual after NNUE blending and before rule50 damping and existing TB clamp. Minors 12, majors 24 internal units; total capped +/-96. NNUE weights unchanged. Pawn support is not full defense, and pseudoattack geometry ignores pins. No move ordering or LMR changes.

Independent complete patch against clean Stockfish edb0d9db6731067ec50ce619ff372b463bc4dd5d; do not stack onto legacy E020 or other engine patches. See [common construction](../../native/README.md). Native UCI interface; no external move selector. First establish source/compile/perft/stop correctness and actual activation before a short match against stock Stockfish. No PGN input required to build. No strength claim.
