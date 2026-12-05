# NEXUS N20-02 — PRESSURE
## Attack-first, zero-extra-search research design
**Author:** ChatGPT (design proposal, not owner authorship). **Date:** 2026-12-04. **Status:** design only; no native source edits, build, test, competitive run, or cloud spending authorized by this document. Implementation branch research/nexus-sf20-pressure, parent f5ba7dd0e55fd7754e0c5dda9e8594d4b718a073. This is an independent successor to N20-01 and is not the historical SF19 NEXUS-GEN2. Preserve N20-01 and all active studies.

## 1. Scientific motivation and evidence

Hypothesis: a quiet pawn move creating an attack on an opposing rook or queen contains decision-relevant tactical information not directly rewarded by the native SF20 quiet ordering score. A bounded cheap prior may cause useful moves to be considered earlier. It does not change the evaluation or directly alter the depth policy. Changed traversal can indirectly affect move-count pruning, reductions, TT and history, and may increase or decrease searched work. Neither speed nor Elo is guaranteed.

The supplied historical SF19 100K-node results were M448-ATTACK +35 Elo, M448-ORIGINAL +22, M384 +17, M448-SEVENTH +13. These are reported discovery point estimates, not independently regraded results. The historical [attack-only patch](https://github.com/walterniemi/LOBE/blob/80713b33b683535267e05b507fbfc763ec030e7f/engines/quantum/m448_ablation/M448-ATTACK.patch) verifies the actual mechanism: zero promotion weight, +448 if destination pawn attacks enemy R/Q, no pawn-risk filter. The [ablation protocol](https://github.com/walterniemi/LOBE/blob/80713b33b683535267e05b507fbfc763ec030e7f/engines/quantum/m448_ablation/README.md) uses common fresh reversed-color roots, 80 games per arm. No claim the best observed arm has replicated; related cohorts/arms are not independent. Original M448 patch already used check bonus 16384: 4096 and 8192 are deliberate higher-dose SF20 hypotheses, not a mathematically established conversion of 448. No recorded result for E047-A was supplied; the risk filter is an open question.

The [RAE v2 archived summary](https://github.com/walterniemi/LOBE/blob/80583a5fbad02bc6ac497749477c3130140cfd99/research/engine/evidence/arena-recent/rae-quartet-100k-v2/summary.json) records DEFER 25/34/21, 80 games, +17.39 logistic Elo, paired-bootstrap interval [-26.11,+61.43]; mean reported nodes/move 80886.7 vs control 81489.1 and NPS 950066 vs 972026. These are unlike-position aggregate measurements, not a marginal node saving or isolated speed measurement. REDUCE 0, END -17.39. No robust strength claim. QREL-1 is ordering, not depth relief, so its reported reversal warns that ordering is also subject to selection bias. Park additional recursive work, not declare it disproven. Do not pool historical SF19 or different baseline data with this study.

## 2. Frozen native baseline

S020 = SF20-dev 96b1f64ec4b4bf725e6e5443fe99d14bac003f81, nn-cffaa7088d7d.nnue, default bench 1473344. This is a development snapshot, not the final SF20 release. Use the pinned upstream submodule, full verified net hash, identical compiler/architecture/options within each stage, and the existing QUINTET-RD build/activation/arena framework, adapted from N20-01. Every arm starts from pristine S020; no stacking on an unverified predecessor. Preserve upstream GPL source/license and notices. No alterations to the original N20-01 or QUINTET folders, registry, builds, plans or output. Use separate manifests and locks. Port independently to official SF20 when available and retest.

## 3. Three candidates, one mechanism per contrast

| Arm | Bonus for eligible quiet pawn move | Question |
|---|---|---|
| S020 | 0 | Unmodified control |
| PRESSURE-A4096 | 4096 * A | Primary: unfiltered attack-only, closest mechanism to historical M448-ATTACK |
| PRESSURE-G4096 | 4096 * A * (1-G) | Does the enemy pawn-guard filter add value at the same weight? |
| PRESSURE-A8192 | 8192 * A | Does greater attack prior improve or distort ordering at the same predicate? |

N20-01 PA4096 is an optional matched lineage comparator, not a new arm; if included, it must first pass its own full native gates. G4096 vs PA4096 isolates removing the promotion bonus while retaining the guard. A4096 vs G4096 isolates the guard, A8192 vs A4096 isolates the weight. No separate low-dose 448 competitive arm by default; an optional offline counterfactual score replay at 448 estimates local displacement without playing games, not strength.

### Exact predicates and insertion point

Only Type==QUIETS in src/movepick.cpp MovePicker::generate_and_score at exact pinned revision. Ordinary pawn move (pt==PAWN, move.type_of()==NORMAL), empty destination by native quiet generation, depth>0, not the TT move. Do not promote captures, promotions, evasions, castling, qsearch, ProbCut or king moves. Native generation may be pseudo-legal; do not add an expensive legality check just for ordering; native search still handles legality. The TT move is separately emitted first. Use native side-to-move us.

T = Attacks::attacks_bb(PAWN, to, us) using the **non-template SF20 API**. A = bool(T & pos.pieces(~us, ROOK, QUEEN)). G = bool(T & pos.pieces(~us, PAWN)). By reversal of pawn attack geometry, G detects opposing pawns that attack to. Pushing a normal pawn one or two ranks makes its from/to attack masks disjoint; no extra source-square mask is needed for this per-moving-pawn definition. This does not establish a new threat from the side as a whole, a legal enemy pawn recapture, a forced response or a safe threat. No promotion predicate, SEE call, new attack map, extra recursive search, make/undo, per-move allocation or history mutation.

Pseudocode (design, not compiled):
    if constexpr (Lobe20::enabled)
        if (pt == PAWN && move.type_of() == NORMAL && depth > 0 && move != ttMove)
        {
            const Bitboard t = Attacks::attacks_bb(PAWN, to, us);
            if (t & pos.pieces(~us, ROOK, QUEEN))
            {
                if constexpr (arm == G4096)
                {
                    if (!(t & pos.pieces(~us, PAWN))) value += 4096;
                }
                else value += arm == A8192 ? 8192 : 4096;
            }
        }

Compile-time arm selection. Keep native score arithmetic/read order, check bonus and lesser-threat term intact; append after native quiet score and before m.value = value. OFF must eliminate the intervention and preserve exact baseline score/trace. Do not alter native sorting limits or GOOD_QUIET threshold. A bonus may cross either boundary; measure that, not claim stage-preserving behavior. Per-move maximum 8192. Both A4096 and A8192 need only the same cheap bitboard operation; G4096 adds a guard lookup on qualifying moves. Actual throughput must be measured.

### Possible later evolution — not admitted

PRESSURE-FORK (bonus 4096 for one R/Q and 8192 for two) is a prospectively proposed selectivity variant, not part of this three-arm screen. It would require A4096 and A8192 as matched controls and fresh cohorts; evaluate natural double-target coverage first. Do not add slider/knight pressure, pinned-target bonuses, reduction relief, promotion weighting or SEE safety in this generation. Avoid repeating the overloaded older FUSION naming and mechanisms.

## 4. Mechanical and activation admission before competitive expenditure

Reuse the QUINTET pattern: S020 plus three independent COMP/OFF/COUNT twins (10 builds, assuming all three approved), isolated apply/reverse/reapply, header identity, full NNUE digest, exact parent/OFF bench 1473344, COMP/COUNT bench equality; compile unit tests under warning-as-error; native perft, UCI stop, Chess960 and standard move correctness. Tests cover both colors (mirrored fixtures), single/double pushes, zero/R/Q/both targets, guarded versus unguarded destination, excluded TT move, captures, promotion, evasion, qsearch. Test positive and negative fixtures against actual native predicates; pure boolean helper tests alone do not verify geometry.

The existing N20-01 audit must be adapted: no promotion/SEE/depth/history-specific gates for PRESSURE. Never copy earlier pass flags. Use 128 unique independent diagnostic positions (include neutral unselected positions and predeclared threat strata, report separately; expand by a frozen amount only if sparse). Run normalized OFF/S020 and COUNT/COMP parity at 100K and 1M. Count generated eligible moves, actual attack candidates, guarded subset, raw/awarded points, both-target cases, nearest native ordering-score gap bins (<=448, <=4096, <=8192, >8192), native sort and good-quiet threshold crossing, actual emitted quiet-order rank displacement on same-list copies excluding TT. Separate pseudo-legal scored moves from actual searched/legal candidates in telemetry if instrumented; never imply all reordered moves searched. For G4096 require natural both-guard states at each budget; for each arm require positive natural applied counts, nonzero rank displacement and changed COMP trace at each budget. If insufficient, pause rather than automatically increasing weights. COUNT only, no instrumentation in COMP. If the difference between A4096 and A8192 is not exercised, do not race duplicate behavior blindly.

Use randomized alternating same-core NPS benchmark with fixed workload and identical compiler/network; repeat at least 10 paired repetitions, report median ratio and spread. Repeatable slowdown >=1% triggers engineering review, not automatic proof of negative Elo. Mixed-core laptop timing is diagnostic only; real equal-time competition on cloud.

## 5. Critical-decision evaluation — secondary, not strength gate

Use existing F002/F004-style full-history workflow, not the single historical CF001 seed as a general test. Freeze a new family-disjoint cohort before any candidate searches. Suggested 192 position families: 64 naturally attack-positive unguarded, 64 attack-positive guarded, 64 neutral controls; root strata are convenience samples, not the natural game population. Balance colors and phase, include both queen and rook targets and hanging pawn sacrifices. Select by static board predicate, not favorable candidate results. Report aggregate and each stratum separately; do not estimate population-wide Elo from enriched data.

At 100K and 1M nodes compare S020 and all admitted arms: chosen move, actual nodes, completed depth, root PV, first appearance of qualified preferred move in completed iteration, normalized traces. Record native cutoff/re-search counters in diagnostic-only build where possible. Blind grade distinct candidate/baseline successors using same frozen unmodified referee, identical full replay history, equal budgets and stable exact scores at D26/D28/D30 (or preregistered equivalent with clear convergence rule); mate/missing/bound/unstable cases unresolved. If all choices identical, zero decision difference; otherwise signed reference-relative improvement in mover's perspective, no clipping, unresolved rate separate, bootstrap by family. Report harmful as well as helpful changes. Earlier PV appearance is not causal proof of fewer total nodes; fixed-node budget may mask efficiency. No outcome-derived weight tuning or elimination by this enriched benchmark. Paired games are primary under Director RD-002 rules; a narrower diagnostic may explain failures and reduce engineering risk, not override a valid competitive outcome.

## 6. Competitive pipeline (RD-002 §10)

Source: [owner decision record](https://github.com/walterniemi/LOBE/blob/80583a5fbad02bc6ac497749477c3130140cfd99/Stockfish2LOBE/evidence/RD-002-enhancement-plan.md). Explicit go and frozen plan per stage, no launches or cloud spend by this design.

- Stage 1: 100K nodes/move, 700 pairs (1400 games) per engine vs S020; three arms = 4200 games total if all admitted. Pilot one reversed pair per arm, counts toward frozen total, inspect mechanical integrity; not a strength test. One thread, 32 MiB, MultiPV 1, no ponder/tablebases, normal UCI state retention. Common balanced openings, independent previous-study exclusions, disjoint diagnostic/confirmation families; record cap draws and interruptions separately. Existing QUINTET node runner can be reused in isolated registry/output. Worker count follows measured capacity, not legacy OCTET four-game cap. No laptop timed matches.
- Archive only if 95% upper bound <0, or mechanical/activation failure. Otherwise Stage 2 eligible. Rank by shrunken observed Elo (normal prior mean 0, SD 2, sensitivity SD 5; use actual paired standard error), mechanism plausibility, and portfolio diversity. Predeclare primary A4096, guarded/intensity contrasts secondary; correlated same-root arms use paired contrasts and uncertainty. 2–4 finalists across the broader portfolio, not necessarily all Nexus arms. Stage 1 CI about ±10 Elo is an estimate from prior measured pair variance, not a new measured interval. No claim of small gains even if lower bound >0.
- Stage 2: 500K–1M nodes/move, about 20000 games per finalist on cloud, independent roots, separate run approval and frozen budget. Use actual pair variance; expected ±2.4 Elo from prior estimate is approximate. Retest selected arms against S020 and use matched comparisons where approved. Do not tune on confirmation. Freeze Stage 2 strength rule before play; do not treat a neutral result as a win.
- Stage 3: cloud-only real 60+0.6, then 180+1.8 for scalers, separately approved. Existing QUINTET --ms is fixed movetime, not a real increment clock. Use validated Fastchess/clock backend, dedicated homogeneous cores, balanced assignments, no concurrent referee workload. Same frozen baseline/net/hardware, actual clock receipts and PGN, forfeits/crashes, preregistered pentanomial SPRT or powered paired fixed-length test, report Elo scale, CI, LLR/bounds, cap and stopping reason. No pooling across budgets. Correct selection bias and multiplicity; independent repeat if selected. No competitive SF20-release claim until rebase and matched independent validation.

## 7. Exchange deferral — separate successor experiment, not bundled

DEFER-2A is a proposed independent ordering-only contrast. Reuse verified QUINTET DEFER-G2I queue and ordinal-control strategy, not create another capture scheduler. The original equal-material and level/ahead gate becomes a *moderate behind* gate: proposed -3*PawnValue <= ss->staticEval <= -PawnValue and -3*PawnValue <= eval <= -PawnValue, both valid/nondecisive. PawnValue=208 internal units, so [-624,-208], not displayed cp. This threshold is an engineering starting hypothesis; no assumed benefit. Keep equal nonpawn material and equal pawn counts to isolate positional disadvantage; keep all existing non-PV, depth>=4, no-check, no previous capture, no TT-PV/followPV, no excluded search, no mate, own king-blocker and other safeguards. For stronger material disadvantage or decisive evaluations, remain native. Verify exact eval inputs and guards at pin before implementation.

Only after native good-capture SEE qualification, same-type N/B/R, normal legal nonchecking capture, one apparent forward nonking, nonpromotion, unpinned recapturer, no remaining own attacker; queue max 16, protect native first legal move, TT move and quiet-skip threshold. Reuse native ordinal reconstruction for reduction/LMP/stack/late eligibility/searched-list consumers, protect actual counts for terminal/root bookkeeping, never drop queue on quiet skipping. Audit all ordinal-dependent consumers and queue emission exactly once; ordering affects alpha/history/TT so not a full counterfactual traversal. Additional conservative guard proposal: reject a target that currently attacks an own R/Q/K under the parent occupancy (cache/look up only after narrow eligibility; audit pins and cheap proxy false negatives). This proxy cannot certify no defensive necessity. If this guard is adopted, isolate its effect from changed eval gate via a matched arm before attributing improvement to being behind. Keep first variant as gate-only port, guard as later safety ablation. No extra one-ply reduction in 2A. Capture savings are a hypothesis, not guaranteed; compare same-root matched depth/decision quality/cutoff and observed deferred versus searched counts.

DEFER-2B (additional reduction) and 2C (combination) are deliberately parked. Any later 2B must use native integer reduction boundaries, demonstrate real depth dose and preserve verification; separate design and approval. No automatic anti-liquidation rule: exchanges can save losing positions.

## 8. Future integration — not an engine now

PRESSURE + DEFER-2A only after independent evidence; preregister four-cell S020, PRESSURE, DEFER-2A, both, common paired openings, interaction on paired score scale = both - PRESSURE - DEFER + control, confidence intervals and joint activation/runtime; compare against best single arm and verify fresh holdout. Never add Elo estimates. DISCOVERY-8 DEPENDENCY overlaps threat ordering and additionally modifies quiet futility in its v2 spec; treat as compound intervention and never combine without independent factorial; if separating its ordering effect is desired, need ordering-only DEPENDENCY comparator. Reference [RD-003](https://github.com/walterniemi/LOBE/blob/80583a5fbad02bc6ac497749477c3130140cfd99/Stockfish2LOBE/evidence/RD-003-discovery-v2-spec.md). FLOW, DISSENT, END, KHC, CALIBRATION and additional searches parked as a portfolio decision, not falsified in general.

## 9. Handoff

First build A4096 and G4096; A8192 is predeclared intensity control, admission subject to audit, all arms frozen before competitive opening selection. No claim any arm is stronger. Next implementation: clean independent patches against pinned source, unit fixtures and registry, adapt N20-01 gates, verify benchmark and audit, then owner-approved match plans. N20-01 existing source remains unvalidated at native build level per its README; do not present its earlier helper tests as certification of this design.
