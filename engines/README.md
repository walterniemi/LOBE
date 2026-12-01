# LOBE OCTET — experimental engine lineages

Eight named challengers with independent hypotheses and concrete native starting variants. This is an experimental design registry, not a distribution of eight new binaries.

Base research snapshot: `04030883dc0d6767b0f8c6e5b9dc97b6e53926fc`. Upstream Stockfish 19: `edb0d9db6731067ec50ce619ff372b463bc4dd5d`. Existing source patches are pinned by Git blob SHA in each engine's configuration.

| Lineage | Initial variant | Foundational question |
| --- | --- | --- |
| [MAGNITUDE](magnitude/) | M384 | A sparse additive pawn-threat ordering bonus improves short-budget search without changing evaluation. |
| [VELOCITY](velocity/) | M320 | Smaller ordering perturbations retain useful baseline history information and reduce wasted search. |
| [KRAKEN](kraken/) | M448 | Moderately greater quiet-pawn threat priority improves discovery of consequential threats before a short search expires. |
| [TITAN](titan/) | M512 | A larger additive tactical ordering bias can be beneficial at very short budgets, but may over-prioritize weak pawn threats. |
| [KHEPRI](khepri/) | P384 | Seventh-rank moves with a vacant forward promotion square are more useful to prioritize than the original seventh-rank proxy. |
| [SENTINEL](sentinel/) | A384 | Suppressing the major-piece attack bonus when an enemy pawn attacks the destination avoids misleading tactical priority. |
| [NEXUS](nexus/) | PA384 | Promotion readiness and attack-risk filtering may complement each other rather than simply add independent benefits. |
| [QUANTUM](quantum/) | QIMO | A classical nonlinear interaction between two binary features can improve ordering relative to additive weights. |

## Common short-time protocol

[common.json](common.json) defines the matched baseline and time controls; [roster.json](roster.json) enumerates engines. Each `engine.json` is a versioned design record, not an executable's UCI configuration file.

Start at 10+0.1, one thread per side, 32 MiB hash, MultiPV 1, ponder off, full strength, tablebases off, identical effective network hashes and build settings. Four independent games maximum and no concurrent experiments. Normal UCI retention within games. Use matched fresh opening pairs, reverse colors and balance execution order. One pair per challenger is a functional pilot, five cumulative pairs a preliminary screen, twenty cumulative pairs an exploratory screen. Admit bounded batches around five minutes; a game in progress may finish later. Do not auto-launch matches. Fixed 100K nodes/move is a separate diagnostic, not an equal-time result. Longer 60+0.6 requires separate approval. For a later Stockfish revision, freeze a new matched upstream/control, port and revalidate patches; never silently replace the opponent.

## Feature contract

For quiet normal pawn moves, existing patches add `wp*p + wa*a + wi*p*a` to native ordering score. The original seventh-rank proxy checks relative destination rank 7 and absence of enemy pawns in the mover's pawn attack mask from the source; it is NOT a true passed-pawn test. Promotion-ready checks relative destination rank 7 and an empty forward promotion square; it is NOT a guarantee of safe promotion. Major attack checks enemy rook/queen in the pawn's attack mask from the destination. The pawn-risk filter also requires that mask not contain an enemy pawn (opposing pawn attack on destination); it is NOT a full SEE or tactical safety guarantee.

## Build and validation

Use the established [E020 build instructions](../research/engine/experiments/E020/SPEC.md), [E047](../research/engine/experiments/E047/SPEC.md), and [E048](../research/engine/experiments/E048/SPEC.md). Each initial patch applies separately to a clean pinned upstream checkout in an isolated worktree. Do not stack overlapping alternative patches; verify the recorded Git blob before applying. Reuse the frozen M384 binary only if its exact recorded hash and effective networks match. Build candidate and control with identical compiler/architecture settings. Record binary, patch, upstream, net, compiler and UCI hashes. Gate perft (start depths 1–4 and Kiwipete depth 3), legality, UCI stop/time management, standard and Chess960 move behavior, and zero-change equivalence when applicable. No build commands are executed here.

## Evidence and evolution

Keep raw PGNs, paired opening IDs, actual node/time measurements, feature activation counts, signed reference-relative regret, unresolved evidence and confidence intervals. Record incomplete pairs and failures separately; never count a cap-aborted game as a draw. Distinguish correctness, decision quality, resource efficiency and playing strength. Check independent fresh cohorts, not merely known exact-root exclusions. Compare alternative predicates with common weights and coefficient sweeps with common predicates; do not confuse these contrasts. NEXUS uses the P/A factorial; QUANTUM uses single-feature and interaction controls. Exploratory best-of-eight selection requires independent confirmation. Do not schedule duplicate unchanged executables under different names.

Future N004, ACQ, POL, RISK/VOC and ISA successor designs are expressly unimplemented and default off. Teacher acquisition is offline; it must not consume match nodes. E018 fixed-node-only intervention is not a distinct timed challenger. Any model must use accepted development evidence, independently held-out games/lineages, frozen hashes and integer/native parity before play. The frozen SANI drafts and all active experiments remain untouched.

**No build, training, run, test, or competitive claim is implied by these folders.**
