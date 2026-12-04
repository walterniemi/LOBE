> **SUPERSEDED — DO NOT IMPLEMENT.** Revision 2 is based on the pinned SF20 QUINTET-RD branch and corrects coefficient scale, evaluation protocol and authorship. [Current specification](https://github.com/walterniemi/LOBE/blob/1fe927f88b70605ee69e75485584246cd257267d/engines/nexus/sf20/DESIGN.md). Original revision below is retained for traceability.

# NEXUS–SF20 | Context-adaptive threat prioritization (N20-01)

**Design owner:** LOBE research director. **Design proposal:** ChatGPT, 2026-12-04.
**Status:** design only; default off; no patch, build, training, match, or strength claim authorized by this record.
**Branch:** research/nexus-sf20-challenger. Independent of active CFA, Forge, SANI and Quantum studies.

## 1. Competitive objective

Beat a frozen, unmodified Stockfish opponent at equal wall-clock time, with particular emphasis on 60+0.6 and 180+1.8, without a material short-time regression. The target is a reproducible positive gain, not a promised Elo number. Stockfish 20 has not been verified as released as of this design date. Start engineering from the documented SF19 pin edb0d9db6731067ec50ce619ff372b463bc4dd5d; freeze an exact current-development SHA for competitive trials before any run. Once an official SF20 tag exists, port independently, revalidate, and repeat the full decisive match against that exact tag. Do not pool results from different baselines. Upstream releases: https://github.com/official-stockfish/Stockfish/releases.

The design extends NEXUS PA384 (E047-PA) rather than the Quantum relational or FLOW studies. Existing PA384 is an unverified patch, not an established strength gain. No change to original registry, binary, network, main branch, or upstream submodule.

## 2. Hypothesis

A quiet pawn move that creates a concrete promotion or major-piece threat should receive a bounded ordering prior only when the threat is plausibly actionable. The usefulness of this independent chess signal may differ with nominal remaining search depth and native history agreement. Preserve native history learning and alpha-beta correctness. The first intervention is local to move ordering: no additional direct pruning, reduction, extension, history mutation, TT mutation or NNUE modification. Indirect search-order effects on all of these mechanisms are expected and measured.

This follows the methodological caution in NativeEngineEngineerReport.md: a shared continuation-history mutation can affect several pathways and can cause negative outcomes. N20-01 does not write history entries. It is separate from the CFA recovery program and cannot count toward its gates.

## 3. Native implementation contract

Inspect and pin src/movepick.cpp and movepick.h, position.h and SEE implementation for the selected upstream revision. In the inspected development source, MovePicker::generate_and_score<QUIETS>() accumulates main, pawn and continuation histories, lesser-piece threat effects, low-ply history and a check bonus; its quiet score also affects sorting and GOOD_QUIET membership. A source port must verify every dependency rather than blindly apply an SF19 diff.

Only ordinary quiet pawn moves in the main search quiet stage are eligible. TT/capture/evasion/qsearch/ProbCut stage generation and native check bonus are unchanged. No additional generation, make/undo, network inference, attack-map recomputation or allocation in the hot path. The only optional added expensive operation is one existing native SEE call per eligible move, independently ablated.

Parent-position feature definitions, exact (all booleans):
- P: relative_rank(us,to)==RANK_7 and the square to+pawn_push(us) is empty.
- A: destination pawn attacks intersect enemy rook or queen AND no enemy pawn attacks the destination (reuse the same reverse-symmetric pawn mask).
- G: P or A. If false, return zero immediately.
- S: native pos.see_ge(move,0), evaluated once only when G is true in the SEE arms. Verify the upstream quiet-move SEE semantics. S is a material-risk proxy, not proof of safe promotion or threat conversion.
- Hm = mainHistory for the current side/move, Hc = first-lag continuationHistory for the moved piece/destination. Use local values already loaded in quiet scoring. H = 2*Hm+Hc in at least 32-bit signed integer. No history access outside existing valid context.
- d: remaining nominal depth available to MovePicker, not root iteration or selective depth; if d is not available or does not represent this quantity in the selected pin, leave depth arm unimplemented until a minimal audited interface exists. Never infer depth from ply.

P/A are the existing Nexus predicates. Their simple geometry is intentionally not a guarantee of tactical soundness. No opponent king threat, check, passed-pawn, pin, SEE or safety claims beyond the definitions above.

## 4. Candidate ladder (freeze separately, no shotgun combinations)

| Arm | Bonus in ordering units | Question |
| --- | --- | --- |
| SF | 0 | Unmodified matched control |
| PA | 384*(P+A) | Reproduces original Nexus PA384 |
| SAFE | 384*(P+A)*S | Does native SEE suppress misleading threats? |
| DEPTH | w(d)*(P+A) | Does smaller deep-node perturbation improve transfer? |
| CONTEXT | w(H)*(P+A) | Does native history disagreement warrant a bounded prior? |
| FINAL | A predeclared combination of independently supported arms | Is the interaction beneficial after revalidation? |

Frozen initial schedules (proposals, not fitted parameters):
- w(d)=384 for d<=3; 256 for 4<=d<=7; 128 for d>=8.
- w(H)=384 for -2048<=H<=2048; 128 otherwise. Hypothesis: strong native history is more informative than an uncalibrated semantic prior; the neutral-history region has the greatest opportunity. Both strong positive and strong negative history receive the same conservative perturbation. No changes to stored history.
- All additions are nonnegative, total <=768, no interaction term in N20-01.
- SAFE is hard-gated: if a sacrifice is valuable but SEE-negative, it retains ordinary Stockfish ordering (no penalty). DEPTH reduces the bonus at deeper remaining nodes; this is a testable direction, not a claim about scaling. Alternative schedules require fresh development cohorts and recorded multiplicity.
- FINAL may only be registered after standalone data, with exact formula and parameters frozen before opening selection; never promote a post-hoc best combination on the same holdout.

Reference pseudocode (not an apply-ready patch):
    if (!ordinaryQuietPawn) return 0;
    p = promotionReady;
    a = pawnRiskFilteredMajorAttack;
    if (!(p || a)) return 0;
    // select exactly one arm at compile time
    if (arm == SAFE && !pos.see_ge(move, 0)) return 0;
    int w = 384;
    if (arm == DEPTH) w = d <= 3 ? 384 : d <= 7 ? 256 : 128;
    if (arm == CONTEXT) w = abs(2*Hm + Hc) <= 2048 ? 384 : 128;
    return w * (int(p) + int(a));

Use compile-time arm selection to preserve zero-arm identity and avoid per-move dispatch. Explicitly measure changed GOOD_QUIET membership and partial-sort behavior; additive scores can cross native thresholds. Do not assert that stages are preserved simply because capture and TT logic is unchanged. A strictly stage-preserving comparator is a potential separate experiment, not part of N20-01.

## 5. Evidence acquisition and gates

### Engineering
- Isolated worktree per candidate, exact upstream commit and patch hashes, same compiler/options/architecture/PGO method and effective network hashes for both sides; record binaries and UCI configuration. Keep GPL notices and source availability.
- Zero-arm equivalence: same bench and deterministic one-thread fixed-node search output across a frozen suite; compare nodes, scores, PVs, bestmoves. Unit tests for all P/A/S combinations, both colors and relative ranks, occupied promotion square, enemy pawn attacks, quiet/capture/evasion exclusion, d=3/4/7/8 and H=-2049/-2048/2048/2049. Check legal move generation, standard/Chess960, start perft 1–4, Kiwipete perft 3, mate, stop, time management, and transposition integrity.
- Diagnostic builds only: feature activation by depth, SEE call/pass rate, changes in ordering and stage, first-move beta-cutoff rate, re-search rate, root depth, nodes, elapsed time, and signed referee-relative regret on independently selected positions. No instrumentation in timed release builds.
- Paired benchmark on randomized alternating candidate/control order, idle physical cores, record median and variability of NPS. Treat a repeatable 1% slowdown as a review trigger, not an automatic proof of loss. No automatic runs.

### Competitive design
- Use paired reversed-color fresh opening roots from frozen books with lineage-level holdout; identical roots across arms for the development contrast; independent confirmation roots. Randomize execution order and balance hardware. Threads 1, Hash 32 MiB, MultiPV 1, ponder off, no tablebases, same network. Keep within OCTET four concurrent games, one active experiment, five-minute soft admissions, and explicit owner approval per run. Retain actual times, nodes, PGNs, errors and complete pairs; never score incomplete games as draws.
- Functional pilot 1 pair, then 5 and 20 pairs at 10+0.1 per approved arm following common.json. These are correctness/large-regression screens, not Elo evidence. Separate 100k and 1M fixed-node diagnostics are not wall-clock tests.
- Proposed primary strength screen 20+0.2 (or 30+0.3 if budget permits) on fresh balanced pairs. Start with PA versus SF; compare SAFE/DEPTH/CONTEXT against PA and SF as resources permit. Neutral short-budget results may proceed if an explicit depth-scaling hypothesis and diagnostic evidence justify it. No fixed point-estimate winner selection.
- Independently test frozen finalist against the matching SF baseline at 60+0.6; then 180+1.8 for scaling. Prespecify a pentanomial SPRT (illustrative normalized Elo bounds 0,2; alpha=beta=0.05) or a fixed-length test with sample size computed from pilot pair variance. State test model, bounds, actual LLR and W/D/L, pentanomial, Elo scale and CI. For fixed-length design, if pair total scores X in [0,2] have variance v, approximate games needed for Elo effect delta near zero at two-sided 5% and 80% power by N=2*v*(1.96+0.84)^2/((ln(10)/800)*delta)^2; recompute from actual observed v and verify assumptions. A few dozen games are not enough to certify 1–3 Elo. If compute budget cannot support required precision, verdict is inconclusive. Do not change bounds mid-run; report stopped runs.
- Only a single preselected finalist uses the confirmatory holdout. If several are advanced, use a preregistered multiplicity adjustment or independent replicated confirmation with a stated selection process. No pooling development and confirmation to inflate significance.
- Advance to SF20 release testing only after correctness, independent LTC positive evidence, no substantial regression at STC and reproducible deep scaling; define any noninferiority margin in the frozen plan before launch. Repeat at competition thread/hash/time configuration as a separate stratum. An internal Elo gain vs SF19 does not establish a win vs SF20. External tournament admission depends on organizer rules for derivative engines.

## 6. Risks, disconfirmation and scope discipline

- Feature activation may be too rare, native ordering may already encode relevant information, or extra SEE cost may outweigh any benefit.
- Parent geometry can misrank blocked or tactically unsound threats. Native history may be more reliable than fixed bonuses; DEPTH could attenuate real deep-search gains and CONTEXT could protect mistaken negative history.
- Improvement in referee regret or root depth is not a substitute for time-control playing strength. No meaningful positive LTC confidence result means no demonstrated competitive improvement.
- Do not combine with RISK/VOC, POL, custom NNUE, Quantum FLOW, or continuation-history transactions until independently validated. Future N20-02 (optional one-ply LMR relief) would be a separate proposal after N20-01 evidence and review, not an authorized implementation.

## 7. Deliverables and review

This file is the specification only. Next engineering deliverables, subject to owner approval: pinned upstream source audit, isolated patch per arm, C++ truth-table tests, benchmark manifest, preregistered match plan, and read-only independent audit before any expensive run. Preserve all failed results. No engine name/version or claimed strength shall imply official Stockfish affiliation.

References:
- [Nexus original registry](../README.md)
- [Common OCTET protocol](../../README.md)
- [E047 original patch](../../../research/engine/patches/E047-PA-combined.patch)
- [Research charter](../../../research/engine/CHARTER.md)
- [Native engineering report](../../../NativeEngineEngineerReport.md)
- [Quantum Generation II](../../quantum/generation2/README.md)
- [Stockfish developer documentation](https://official-stockfish.github.io/docs/stockfish-wiki/Developers.html)
- [Fishtest FAQ](https://official-stockfish.github.io/docs/fishtest-wiki/Fishtest-FAQ.html)
