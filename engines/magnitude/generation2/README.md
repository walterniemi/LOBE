# Forge–Magnitude Generation II: four competitive native entrants

Four frozen hypotheses derived from M448, not trained Forge NNUE exports.
All use the pinned Stockfish19 full network and unchanged evaluation,
pruning, captures and TT. The Forge neural family remains a separate
lineage; the SmallNet hybrid is deferred pending its compatible native
patch and a same-architecture control.

| Entrant | Change |
| --- | --- |
| FORGE-VANGUARD | 576 promotion / 320 attack |
| FORGE-HAMMER | 320 promotion / 576 attack |
| FORGE-RESONANCE | M448 multiplied by bounded compensatory history gate |
| FORGE-TRIDENT | 448 promotion; rook 320, queen 576, double major threat 768 |

The original seventh-rank proxy is retained, not a true passed-pawn
test. RESONANCE reads native quiet ordering score before the existing
check bonus, not a calibrated probability. TRIDENT does not certify
tactical safety. Scores are ordering units, not CP. All four are
alternative patches against clean upstream, never stack them.
VANGUARD and HAMMER retain combined 896; RESONANCE ranges 0–1344;
TRIDENT ranges 0–1216. No new search or neural inference operations.

## Build (Windows PowerShell, separate worktree)

Stop active games/reviews/builds; never switch an active checkout.
From the original LOBE checkout:

    git fetch origin
    git worktree add --detach ../LOBE-forge-mag2 origin/research/forge-magnitude-gen2
    cd ../LOBE-forge-mag2
    py -3 -u engines/magnitude/generation2/build_four.py
    py -3 -u engines/magnitude/generation2/build_four.py --build

Optional --only FORGE-VANGUARD builds one first; omit --only on resume.
Defaults use original LOBE's initialized upstream and full NNUE;
override --upstream, --nnue, --bash, --out if necessary. Existing shared
native build helper is reused strictly as infrastructure; no Quantum
policy is applied. Each candidate gets its own detached upstream
worktree and logs, with patch check, frozen hashes, perft, UCI legal
fixed-node/time and stop gates. Build failures are retained; do not
delete active locks or overwrite incomplete builds. A full successful
build writes ../LOBE-Arena/forge-magnitude-gen2-build/engines.json.
No games auto-launch. Four entrants only; use the existing verified
Stockfish19 and M448 as external controls when available.

## Competition

Same full NNUE, 10+0.1, one thread, 32 MiB hash, no tablebases,
balanced fresh reversed opening pairs, identical hardware/concurrency.
Start with functional pilot, then screening; independent confirmation
for any winner. Direct comparisons against Quantum are valid only with
matched resource conditions. Existing Forge SmallNet competitors can
also enter, but do not attribute differences to a single mechanism
across architectures. No competitive results are claimed.

## Verification

Standalone C++17 policy tests run with -O2 -Wall -Wextra -Werror,
including extreme native scores, all binary feature combinations and
bounded monotonic history gate. Native integration/build/perft/UCI
execution on Windows remains pending. The four patches inherit the
exact context of E048-M448, with separate policy calls and identical
tested header. 
