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
