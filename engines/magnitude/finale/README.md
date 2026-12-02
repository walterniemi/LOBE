# RELAY-BASTION — Championship Finale

One new frozen native challenger, descended from the two Generation III
candidates. RELAY scored 20.5/40; BASTION scored 19.5/40 against the
matched full-network Stockfish19. These exploratory results do not
establish strength superiority. The hybrid is a new untested entrant.

## Exact policy
Within the existing normal quiet pawn branch only:
- RELAY base = 448 for a major-piece attack plus 128/288/576 for a
  destination on relative ranks 5/6/7 with no enemy pawn in its corridor.
- BASTION multiplier = 1/2 if an enemy pawn attacks the destination,
  otherwise 5/4 if a friendly pawn supports it, otherwise 1.
- Zero base skips support/risk calculations. Maximum 1280 ordering
  units. No double counting, new tuning, evaluation, NNUE, LMR, pruning,
  capture or transposition-table changes. Parent attack geometry is
  a proxy, not full tactical verification or a guaranteed promotion.
- Do not stack the parent patches.

## Build just this entrant
After all matches/reviews/builds have exited, from original LOBE:

    git fetch origin
    git worktree add --detach ../LOBE-finale origin/research/relay-bastion-finale
    cd ../LOBE-finale
    py -3 -u engines/magnitude/finale/build_finale.py
    py -3 -u engines/magnitude/finale/build_finale.py --build

Uses the original pinned Stockfish source and full NNUE. Existing UCRT64
compiler/build and smoke helper are reused without changes. New worktree,
patch check, perft, UCI legal fixed-node/time and stop tests, source and
binary hashes. No new baseline, parent rebuild, automatic tournament or
review. The successful build publishes:

    ../LOBE-Arena/relay-bastion-finale-build/engines.json
    ../LOBE-Arena/relay-bastion-finale-build/RELAY-BASTION/validated.json
    ../LOBE-Arena/relay-bastion-finale-build/RELAY-BASTION/stockfish/src/stockfish.exe

Use the exported name RELAY-BASTION, executable and EvalFile to register
in the championship coordinator. UCI internal name remains Stockfish 19.
Existing RELAY, BASTION and baseline are not altered. Verify identities
against the archived study if reusing the parents or baseline. Use the
same compiler, architecture, full network and match resource settings
as the other entrants. Suggested screen: 40 games, 20 fresh reversed
openings, 10+0.1, one thread, 32 MiB, no tablebases. The organizer sets
the championship roster and schedule. Prior tournament is development
evidence; fresh openings needed. No claims of hybrid strength.

Standalone GCC C++17 policy test (-O2 -Wall -Wextra -Werror
-fsanitize=undefined) passed: 128 corridor geometries and 128
rank/feature combinations, including neutral, risk-overrides-support,
zero, and maximum cases. Native Windows compile and smoke remain
pending. No review backlog required for building.

## 60-game one-on-one match

The separate match runner uses the exact Stockfish19 binary, build plan
and validation receipt from the completed Magnitude III archive; no
baseline rebuild. It also requires the exact Generation III plan to
exclude its 20 roots. All assets must remain at their original locations
(or override --builds / --stock-builds where supported). The full network,
compiler/architecture, candidate patch, both executables and reviewer
provenance are checked. New 30 reversed-color opening pairs, 60 games
total, 10+0.1, Threads=1, Hash=32 MiB, no tablebases. Six concurrent
games, four concurrent independent D15/D20 reviews. Review completion
does not determine match score.

From LOBE-finale (after the one-entrant build):

    py -3 -m unittest discover -s engines/magnitude/finale -p test_protocol.py
    $game = "0,1,2,3,4,5"
    $review = "8,9,10,11"
    py -3 -u engines/magnitude/finale/probe_resources.py --game-cpus $game --review-cpus $review --run
    py -3 -u engines/magnitude/finale/run_finale.py --game-cpus $game --review-cpus $review --run

CPU indices follow the earlier successful 8+4 assignment with two game
CPUs omitted; adjust if actual topology/availability differs. A fresh
6+4 fixed-node contention probe is required. If measured throughput
falls below 90%, investigate placement before explicitly opting in
with --accept-contention. Reuse the existing probe on resume. Probe
roots excluded; exact-root exclusions do not establish independent
opening lineages. --chess-js overrides the existing LobbyChess assets.

Default gameplay admission deadline 3600 seconds (soft; in-flight
games finish). All games use independent immutable acceptance receipts
and legal replay. When games finish, the runner automatically writes
its own review STOP marker: no new reviews, ongoing workers checkpoint
after the current search and classification, then archive. Ctrl+C or
a study STOP likewise drains active games and checkpoints reviews.
No automatic review tail. A new run resumes existing games, clearing
only the runner's own automatic review marker under lock when needed.
If the user created the study STOP, remove it after the previous run
has exited and only when ready to resume. Failed game attempts require
inspection and explicit --retry-failed-games. Optional review-only:
add --review-only --batch-seconds 240 --run; no competitive games.
Existing manual review STOP is never automatically removed.

Output ../LOBE-Arena/relay-bastion-study-v1 and timestamped cumulative
ZIP beside it. Pair-level bootstrap intervals are exploratory.
Pure 60-game scheduling, 6+4 placement, probe and stop-policy tests
passed. Full Windows/Fastchess/Node integration remains unexecuted
for this new runner. No match has been launched remotely.
