# NEXUS–SF20 | N20-01 revision 2 — implementation specification

**Design author:** ChatGPT. **Review:** amendments supplied by the project owner on 2026-12-04; no claim that the owner authored the design. **Status:** proposed, not implemented or authorized to run. Supersedes [revision 1](https://github.com/walterniemi/LOBE/blob/ec6feb0c8b3ef2c06d259d274dfe346b9b43112f/engines/nexus/sf20/DESIGN.md). The original branch/commit is retained as a historical record; this branch is the implementation target.

## 1. Frozen baseline and scope

Parent LOBE commit: 72df47c026020f4517554fb20204542b14410911 (research/lobe20-quintet-rd, includes SF20 source pin, verified QUINTET build documentation and cloud workflow). Upstream control S020: **96b1f64ec4b4bf725e6e5443fe99d14bac003f81**, network **nn-cffaa7088d7d.nnue**, default bench **1473344**. Use the full verified network hash, identical effective options and compiler/build settings within each study. Source: research/engine/upstream/stockfish20-dev-20261130. Do not use SF19, Lichess snapshot, moving master, or a candidate with a different NNUE as the primary opponent. This is an SF20-development snapshot, not a released SF20; later release tests require a separate port and matched validation.

Goal: improve equal-time strength at 60+0.6 and 180+1.8 without material short-budget regression. No promised Elo. Preserve the original OCTET, CFA, Forge, SANI, QUINTET and DISCOVERY studies, source pins and active runs.

## 2. Native intervention

Only normal quiet pawn moves in the main-search quiet ordering stage. Inspect the pinned move picker, history types, depth interface, SEE and stage thresholds before porting. No direct changes to evaluation, history updates, pruning, reductions, extensions, TT, check/capture/evasion ordering, qsearch or ProbCut. Ordering may indirectly affect these mechanisms and good-quiet membership; measure, do not assume stage preservation.

- P = relative destination rank 7 and vacant forward promotion square.
- A = destination pawn attack mask intersects enemy rook or queen and does not intersect enemy pawns (pawn attack on destination).
- S = existing native quiet-move SEE >= 0; one call only in SAFE when P or A is true. Verify semantics; neither SEE nor P/A proves tactical soundness.
- H = 2 * raw mainHistory + first-lag continuationHistory for the candidate, in a signed >=32-bit accumulator; reuse native loads. H measures aggregate history strength, not explicit sign disagreement.
- d = remaining nominal depth in MovePicker; verify actual availability/semantics at the exact pin, not root depth or ply. If unavailable, defer DEPTH pending audited minimal interface.

When neither P nor A holds, return zero immediately. Use compile-time arm selection; no new move generation, make/undo, NNUE inference, allocation, or full attack recomputation. All bonuses are ordering units, not centipawns.

## 3. SF20-calibrated coefficients (mandatory before build)

Reviewer notes native quiet score can span approximately ±180,000, check bonus 16,384 and threat escape up to about 15,000; these are scale references, not empirical score-gap distributions. Verify exact source coefficients, raw history bounds and observed score gaps in the pinned diagnostic audit. 384 is only 2.34% of the check bonus; **4,096 is 25%**, and two active features yield at most **8,192** (50%). Coefficients are frozen initial experimental choices, not optimized values or an assertion of activation rate.

| Arm | Bonus | Role |
| --- | --- | --- |
| S020 | 0 | Unmodified control |
| PA4096 | 4096*(P+A) | Mandatory main additive arm; replaces PA384 as competitive lineage control |
| SAFE4096 | 4096*(P+A)*S | Test material-risk gating at matched weights |
| DEPTH4096 | w(d)*(P+A) | Test remaining-depth adaptation |
| CONTEXT4096 | w(H)*(P+A) | Test history-strength adaptation |
| PA384-HIST | 384*(P+A) | Optional historical reproduction only; never a required competitive arm |
| FINAL | Future preregistered combination | Only after independently supported constituent effects |

Initial depth schedule: w(d)=4096 for d<=3; 2731 for 4<=d<=7; 1365 for d>=8. Intermediate values preserve the original approximate 3:2:1 schedule at the new scale, rounding to integer units.
Initial context schedule: w(H)=4096 for abs(H)<=21845; 1365 otherwise. 21845 is a provisional rescaling of 2048 by 4096/384, **not** a measured SF20 history quantile. Raw H has its own scale; audit its distribution, verify that both bins are populated and report any degeneracy. If the threshold must change, revise/freeze the spec before competitive runs on development evidence only, never tune against the confirmation cohort. All additions bounded in [0,8192]. SAFE only removes added credit from SEE-negative moves; no extra penalty. Test each arm separately against S020 and the matched PA4096 comparator on common paired openings; no stacking or post-hoc winner selection.

## 4. Reuse QUINTET infrastructure — do not modify active study

Use the existing research/engine/experiments/LOBE20-QUINTET build.py, activation_audit.py, arena.py and cloud workflow as the implementation template. Verified Windows build v3 has documented 16-build and activation-audit passes; those are prior QUINTET gates, **not** NEXUS validation. Copy/adapt to an isolated N20-01 experiment directory with its own registry, output folders, manifest and locks, not an in-place edit or new independent framework. Current build assumes a shared lobe20.h; audit has a hardcoded five-arm count and DISSENT-specific gate; parameterize for the NEXUS registry, retaining all generic safeguards. Existing arena supports fixed nodes or fixed milliseconds per move, **not a true 60+0.6 clock**. Reuse paired opening admission, provenance, resume, reporting and game validation; use a separately validated real-clock match backend (e.g. Fastchess) for Stage 3, never present --ms as an increment time control. Cloud packaging must use the NEXUS manifest and new output directory. No copying prior audit pass flags.

COMP = competitive binary, OFF = compiled disabled baseline, COUNT = diagnostic counters with deterministic COMP parity. Require apply/reverse/reapply, network/hash and compiler checks, perft4, baseline/OFF bench=1473344 and COUNT/COMP bench equality per arm, deterministic OFF/S020 and COUNT/COMP UCI trace parity at 100K and 1M, UCI legality/stop/Chess960, unit truth tables for both colors, eligibility, P/A/S combinations, both thresholds and d=3/4/7/8. Record source, patch, full network, compiler, build flags, binary and registry hashes. No COUNT binary in competition. Preserve all failures.

Before spending match compute, COUNT audit on a fresh diagnostic cohort (128 positions minimum, expand by a prespecified amount if sparse) at 100K and 1M. Report by arm/budget/depth: eligible moves, P/A strata 00/01/10/11, H bins, SEE calls/pass rates, applied bonus, native score/score-gap distribution, quiet ordering rank changes, sort/GOOD_QUIET boundary changes, changed normalized traces, cutoff/re-search rates, nodes and elapsed. Use bounded diagnostic sampling or separate replay for ordering comparisons; do not contaminate COMP. Nonzero bonus is not evidence of meaningful reordering; report observed rank changes and changed traces, including rare/null activation. Freeze an activation gate before match admission, including at least observed natural applied events and changed ordering/trace at each diagnostic budget; if sparse or no rank displacement, stop for engineering review, not automatic weight escalation. Benchmark overhead by alternating matched builds under controlled hardware; repeatable 1% slowdown triggers review, not automatic rejection. No extra instrumentation in competitive binaries.

## 5. Approved three-stage evaluation

No timed pilots on the laptop. No inherited 10+0.1 or 20+0.2 screen, four-game cap, or five-minute admission default from SF19 OCTET. Use the approved QUINTET-style scheduler, isolated output, resource-appropriate workers, locks and explicit run approval. No automatic launches. Mixed-core/thermal laptop timing is not evidence of equal-time strength. Fixed-node results measure search decisions under node budget, not NPS or actual timed strength.

| Stage | Budget | Purpose |
| --- | --- | --- |
| 1 | 100,000 nodes/move | Functional pilot, natural activation and paired exploratory screen. Reuse QUINTET plan pattern: one reversed pair per arm then owner-approved screen; 700 pairs/arm is an existing precedent, not automatic NEXUS authorization. |
| 2 | 500,000–1,000,000 nodes/move | Separate deeper confirmation screen on independent opening families; freeze one budget or separately label both. Retain defensible deep scalers despite a neutral shallow result. |
| 3 | Cloud only, true clocks 60+0.6 and then 180+1.8 | Equal-wall-clock strength and scaling, on dedicated homogeneous CPU resources; optional short-clock noninferiority check only on cloud if separately approved. |

Stage 1/2 use one thread, Hash 32 MiB, MultiPV 1, ponder off, no tablebases, identical networks, normal game retention and reversed-color opening pairs. Use fresh frozen cohorts, explicit exclusions for prior studies and independent lineage holdouts, balanced order, separate budget/output manifests. Preserve raw PGNs, moves, node/depth logs, accepted receipts, complete pairs, cap draws and abnormal terminations separately. Never turn interrupted games into draws. QUINTET runner's prespecified game cap is distinct from interruption; report its effect. Worker count per fixed-node plan can vary only under verified deterministic runner conditions. No mixing baseline revisions or combining stage results into one Elo estimate.

Stage 3: freeze finalist, actual clocks, hardware/affinity, paired openings, time/forfeit rules and sample cap before starting. Verify identical cloud builds and baseline bench, fresh activation audit and clock smoke pilot, balanced physical cores, no concurrent analysis, CPU contention/thermal monitoring, real increment handling and full PGN/clock receipts. Record true equal-time NPS and depth. Use a pentanomial SPRT with predeclared Elo scale/bounds (illustrative normalized 0,2; alpha=beta=0.05) or fixed-length paired test powered for prespecified minimum effect, with independent holdout and no post-hoc tuning. For pair-total score variance v, approximate total games near Elo zero for logistic effect delta at two-sided 5%/80% power: N=2*v*(1.96+0.84)^2/((ln(10)/800)*delta)^2; recompute using real variance. Report W/D/L, pentanomial, LLR/bounds, Elo/CI, stopping reason and multiplicity. Few dozen or even 1400 games do not certify a 1–3 Elo effect. If compute is inadequate, report inconclusive. No stage advancement automatically; owner approves frozen gate and budget.

## 6. DISCOVERY-8 overlap and factorial restriction

DISCOVERY-8 DEPENDENCY (reviewer reports 8192 ordering points) also rewards quiet threat creation using native ordering. NEXUS and DEPENDENCY are overlapping interventions, not additive improvements by assumption. Do not combine them in any candidate or promote a best-of-both composite without independently supported arms and a separate preregistered factorial study: S020, NEXUS, DEPENDENCY, both; same source/net/roots and matched settings, report interaction on common paired score scale (both - NEXUS - DEPENDENCY + control), uncertainty, overlap activation and runtime, and validate a frozen combination on a fresh holdout. Verify DEPENDENCY exact source and parameters before any factorial implementation. Also keep Quantum FLOW, RISK/VOC, POL, NNUE and history mutation independent.

## 7. Implementation handoff

This is the only current N20-01 design. Next deliverables after explicit approval: pin source audit and score-scale measurements; isolated registry and per-arm patches; port the QUINTET gates/runner; compile and audit; Stage 1 match plan; independent review. No source patch, executable, test launch or cloud spend in this amendment. All coefficients and gate details not supplied by the owner are proposals for review, not validated optimal values.

References:
- [Pinned SF20 source documentation](../../../research/engine/upstream/STOCKFISH20.md)
- [QUINTET README](../../../research/engine/experiments/LOBE20-QUINTET/README.md)
- [QUINTET registry](../../../research/engine/experiments/LOBE20-QUINTET/registry.json)
- [QUINTET cloud workflow](../../../research/engine/experiments/LOBE20-QUINTET/cloud/README.md)
- [Original Nexus lineage](../README.md)
- [Official pinned commit](https://github.com/official-stockfish/Stockfish/commit/96b1f64ec4b4bf725e6e5443fe99d14bac003f81)
