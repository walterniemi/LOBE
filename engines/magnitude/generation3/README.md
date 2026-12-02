# Magnitude III — six independent native challengers

Pinned upstream Stockfish19 edb0d9db6731067ec50ce619ff372b463bc4dd5d,
full NNUE, no additional neural parameters or recursive searches.
Each alternative patch changes only quiet normal pawn move ordering.
Do not stack them. Existing Forge and Magnitude II remain untouched.

| Engine | Frozen mechanism | Bonus bounds (ordering units) |
| --- | --- | --- |
| MAGNITUDE-VECTOR | Signed change in count of attacked enemy major pieces, retaining original promotion proxy. | -896 to 1344 |
| MAGNITUDE-HORIZON | Reward advance on ranks 5/6/7 only if next square empty and destination not enemy-pawn-attacked; keep major attack bonus. | 0 to 896 |
| MAGNITUDE-BASTION | Modulate M448 by friendly pawn support and enemy pawn risk; risk overrides support. | 0 to 1120 |
| MAGNITUDE-ESCAPE | Add signed pawn-attack danger differential to M448, including ordinary quiet pawn moves. | -256 to 1152 |
| MAGNITUDE-FORK | Reward attacks on two distinct enemy non-pawn, non-king pieces, including minor-piece forks. | 0 to 1088 |
| MAGNITUDE-RELAY | Replace seventh-rank proxy with actual enemy-pawn corridor absence and graded advance ranks 5/6/7. | 0 to 1024 |

VECTOR measures signed change in major-piece attack count, not unique
attack identity or proof of tactical value. HORIZON checks one square
ahead, not a clear entire promotion path. BASTION and ESCAPE use direct
parent pawn-attack geometry, not SEE or child search. FORK excludes
pawns/kings and does not prove that both pieces can be won. RELAY checks
enemy pawns on the pawn's file or adjacent files strictly ahead; this
is passed-pawn geometry, not a guarantee of promotion. Coefficients are
proposed, not tuned or evaluated. The original seventh-rank proxy in
VECTOR/BASTION/ESCAPE/FORK is not a true passed-pawn test.

## Build — separate Windows worktree

Stop all engine jobs before building. From original LOBE:

    git fetch origin
    git worktree add --detach ../LOBE-mag3 origin/research/forge-magnitude-gen3
    cd ../LOBE-mag3
    py -3 -u engines/magnitude/generation3/build_six.py
    py -3 -u engines/magnitude/generation3/build_six.py --build

The builder reuses pinned native build infrastructure, compiles six
challengers and a matched clean Stockfish19, verifies hashes, applies
patches to clean isolated upstream worktrees, and runs perft/UCI smoke
checks. Existing original LOBE upstream and NNUE required. --only NAME
can build one at a time with identical frozen flags; resume without
--only to finish. Separate output ../LOBE-Arena/forge-magnitude-gen3-build.
All seven validated configurations exported in engines.json; it is a
registry, not a GUI-specific import. No matches auto-launch.

## Competition

40 games per challenger, 20 shared fresh reversed opening pairs,
10+0.1, Threads=1, Hash=32 MiB, same full NNUE, no tablebases.
Eight game slots and four independent reviewers desired; only use
simultaneous review after a matching throughput/affinity preflight.
Separate output and fresh cohort from Magnitude II. Existing tournament
infrastructure can consume the validated executable paths. Do not run
the four-variant Forge runner unmodified: it expects different networks.
No new match runner is implied by the build registry.

## Verification

Standalone C++17 header tests passed locally with GCC, -O2 -Wall
-Wextra -Werror -fsanitize=undefined, including all square/color corridor
masks against a brute-force reference and arithmetic bounds.
Native Windows build, perft, UCI smoke and competition remain pending.
No neural training data was required; Guardian/Catalyst remain separate
neural research proposals. 
