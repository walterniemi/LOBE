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

## Competition — 240 games, eight game slots + four reviewers

After all seven native builds validate, run the pure protocol tests:

    py -3 -m unittest discover -s engines/magnitude/generation3 -p test_protocol.py

Choose 8+4 disjoint allowed logical CPUs, preferably separate physical cores.
The example below is illustrative; adjust to your actual CPU topology:

    $game = "0,1,2,3,4,5,6,7"
    $review = "8,9,10,11"
    py -3 -u engines/magnitude/generation3/probe_resources.py --game-cpus $game --review-cpus $review --run
    py -3 -u engines/magnitude/generation3/run_six.py --game-cpus $game --review-cpus $review
    py -3 -u engines/magnitude/generation3/run_six.py --game-cpus $game --review-cpus $review --run --batch-seconds 240

The probe compares 8 isolated game searches with 8 game + 4 review
searches using fixed nodes, measures actual throughput, and records the
CPU masks, environment, network and referee hashes. Below 90% isolated
throughput, investigate placement or explicitly accept contention with
--accept-contention. No proof of physical/thermal isolation.
The probe roots are excluded from the tournament. Fresh 20 shared roots,
reversed colors, 40 games per challenger, 10+0.1, one thread,
32 MiB hash, same full NNUE, no tablebases. Four review workers use the
existing stock D15/D20 LobbyChess analysis. Requires existing
Fastchess, Python chess, Node.js and LobbyChess JS assets; --chess-js
overrides path. Preview does not launch games. --run is explicit.
240-second admission deadline is soft; in-flight games can finish later.
Run the same command to resume; --review-only --run drains review backlog.
STOP prevents new admissions; after exit remove only that study's STOP
when intentionally resuming. Inspect failed attempts before
--retry-failed-games. No automatic retries. Separate study
../LOBE-Arena/magnitude-gen3-study-v1, cumulative ZIP next to study.
No requirement for a completed Quantum study. Exact historical-root
exclusions do not prove independence of opening lineages.
Runner and probe adapt pinned infrastructure, not opponent policies.
Pure scheduler/placement tests passed locally; native Windows integration
and actual Fastchess color/affinity behavior remain unverified.

## Verification

Standalone C++17 header tests passed locally with GCC, -O2 -Wall
-Wextra -Werror -fsanitize=undefined, including all square/color corridor
masks against a brute-force reference and arithmetic bounds.
Native Windows build, perft, UCI smoke and competition remain pending.
No neural training data was required; Guardian/Catalyst remain separate
neural research proposals. 
