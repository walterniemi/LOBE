# LOBE-20 QUINTET — native port specification v1

S020 is the unmodified November 30 upstream development snapshot
96b1f64ec4b4bf725e6e5443fe99d14bac003f81, network nn-cffaa7088d7d.nnue,
published default bench 1473344. It is a development build, not a final SF20 release.
Five independent patches target the upstream submodule root (src/...), never the SF19 tree.
The common header is copied into each isolated patched source checkout by build.py.
Native scoring coefficients are from S020. Experimental admission thresholds are
intentionally unchanged where specified; no tuning on tournament data.

| Arm | Treatment |
|---|---|
| DISSENT-G1 | Original contextual contradiction predicate and +1 requested reduced child ply, native reporting |
| DISSENT-G3P | G1 treatment with original reduction reported to the child when applied |
| DISSENT-G3X | G2 integer-boundary LMR relief plus temporary Step 15 pruning-depth relief |
| DEFER-G2I | Bounded FIFO postpones guarded routine good captures until after good quiets; ordinal-controlled consumers |
| ANCHOR-G2P | At most one requested ply restoration following shallow TT recommendation's completed fail-low, native reduction reported |

## DISSENT

W=(2236G+1160C0+1082C1)/1024 using C++ integer truncation.
Gate G<0, C0+C1>=2048, W<=0, non-PV quiet NORMAL moves at parent depth >=4,
late ordinal, non-TT move, no check/checking move, no excluded search, mate search,
TT PV, extension or decisive alpha/best value. Actual LMR requires d>=2 and d<newDepth.
G1 reports actual reduction. G3P reports native reduction only on an applied event.
Local effective dose uses identical observed child hindsight flags, not a cloned
counterfactual search. Child early exits are unobserved; no assumed dose.
G3X relief rho=512+min(512,(C0+C1-2048)/8); restore one ply if the native
integer boundary is crossed. Step 15 preserves the weighted continuation/pawn
history rejection and adds only positive temporary depth difference
r/1024-(r-rho)/1024, leaving r unchanged. Non-TT restriction excludes singular
extension candidates. Pruning arithmetic uses SF20 coefficients, SEE and futility
unchanged apart from depth input. Changing the pruning estimate can also change
the native futility bestValue update. COUNT observes candidate native rejection
after the adjusted futility check, before the adjusted SEE check. Thus futility_rescue
and see_rescue are preliminary native rejection counts among futility survivors;
rescued_search is the subset surviving adjusted SEE. They are local conditional
observations, not full-search causal results. The LMR part reports actual reduction
as in G2, not pure G3P. Global OFF disables both components; the optional macro
LOBE20_INCREMENTAL_OFF disables Step 15 only. It is not one of the 15 initial builds.

## DEFER

The original geometric routine-exchange proxy is preserved (same-type N/B/R capture,
nonchecking, one apparent forward recapturer, pin/king/promotion protections).
It does not prove an exchange is forced or that the recapture is legal.
Original node safeguards are retained. First legal native move is protected.
New conservative safeguards: maximum 16 deferred captures per node; do not defer
a capture at or beyond the node-entry native quiet-skip threshold. Queue overflow
preserves native ordering for subsequent candidates. Good capture sorting and SEE
qualification precede deferral. The FIFO is separate from SF20's merged bad-move buffer.
Bad captures and bad quiets retain native relative ordering. Quiet skipping cannot
discard the FIFO. Native ordinal for ordinary emission = actual ordinal + pending
deferred count; deferred capture uses the saved good-capture ordinal. First legal
move and terminal/root bookkeeping use actual counts. Direct reduction, LMP,
stack ordinal, late eligibility and searched-list admission use reconstructed
ordinals. Child history reads may consequently see nonmonotone ordinals by design.
This controls direct ordinal effects, not a full counterfactual native traversal:
order changes alpha, history, TT and subsequent pruning. Native generator/stateful
picker integration needs local compile and activation testing; do not infer
strength from synthetic ordinal arithmetic alone.

## ANCHOR

First candidate must be TT move, valid shallow TT value/depth, nondecisive,
non-PV, no checks, mate search or exclusions, nominal depth recorded.
Native SF20 first-move depth uses 5114/5309 thresholds.
Only a completed, nondecisive fail-low with requested depth >= nominal-1 signals.
First qualifying quiet ordinal 2..5, positive SF20 statScore, existing reduced
depth 1..nominal-1, safeguards as in parent. One application per node. Pure reporting
retains native depth-one exception: at d=1 hindsight can absorb the extra ply.
No additional explicit recursive probe or history-update rule.
COUNT completion/cutoff/alpha_raise describes the initial LMR search, not proof
of causal success; subtree_nodes is charged work, not marginal cost.

## Verification and screen

Three modes per arm: COMP, global OFF, COUNT. OFF must match S020 standard bench
and normalized fixed-node traces; COUNT must match COMP. Each must pass startpos
perft4 and exact patch apply/reverse/reapply. Natural activation and trace
differentiation required across audit positions at 100K and 1M; G3X must also show
pruning adjustment. No proxy productivity kill gate. No randomized/admission or
placebo executables in this first build. Gate decisions are mechanical/activation
only. Do not race COUNT builds. Timing is hardware dependent.
The first screen: 700 fresh reversed-color pairs per arm, 100K nodes, 1 thread,
32 MiB hash, 12 game workers, S020 opponent, separate frozen opening block starting
at record 12501 (one-based), 7000 games total. Reject overlaps rather than resample.
The arena uses python-chess under competition rules (checkmate, stalemate, insufficient material,
actual threefold repetition, 50-move rule; no draw claims in advance; owner decision 2026-12-04),
a 300-ply cap scored draw, no eval-based
resign/draw. Runner differences from prior fastchess experiments are explicit;
never pool SF19 and SF20 results. Report paired uncertainty and pentanomial counts;
screen not confirmation of small effects. No automatic strength-based stopping.
No parameter changes during the screen. Equal-time and larger-budget confirmation
are separate experiments.

**Owner decision, 2026-12-04 13:53, at 1,748 of 7,000 games, before the final result.**
This screen is Stage 1 of a three-stage pipeline:
- **Stage 1:** this screen.
- **Stage 2:** 500K–1M nodes per move, about 20,000 games, 2–4 finalists.
- **Stage 3:** real time controls.

An arm is archived only if its 95% upper bound is below 0 or it fails its mechanical
checks. Every other arm is eligible for Stage 2. Finalists are chosen by shrunken
estimate (prior SD 2 Elo) and mechanism plausibility. Full text: LOBE RD-002 §10.

## Status at implementation

Exact upstream source inspected; patches generated independently and their 63
hunk contexts and reverse reconstruction checked in memory against the pinned
source. Shared helper header and arithmetic tests compiled and run in COMP, OFF,
COUNT and incremental-OFF modes under GCC with undefined-behavior sanitizer.
Full native engine compilation, actual Git apply on Windows, runtime parity,
natural activation, move-picker integration and games remain unexecuted.
RD-002 successor patches were reconstructed from the approved plan; the exact
local successor files were not available for byte comparison. The queue capacity
and first-move/LMP guards are explicit engineering decisions. No claim of exact
migration parity with a local RD-002 implementation or of strength.
