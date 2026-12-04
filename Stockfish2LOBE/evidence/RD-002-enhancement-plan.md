# RD-002 — Enhancement plan for the four leading engine models

**Date:** 2026-12-03
**Status:** Plan only. Nothing has been built or run.
**Requires:** explicit owner authorization. The current CFA governance on `main` says "native architecture modification: NOT AUTHORIZED" (`IndependentScientificAuditorReport.md` §1) and "architectural expansion: frozen" (`CFA.md`). This plan asks for a scoped exception and defines its limits (§9).
**Builds on:**
- `RD-001-independent-assessment.md`
- On `main`: `spec.md` (CFA specification), `CFA.md`, `NativeEngineEngineerReport.md` (CFA-I-002), `IndependentScientificAuditorReport.md` (CFA-I-003), `ComputationalArchaelogistReport.md` (CFA-I-001)

**Evidence labels** follow the auditor's scale (CFA-I-003 §1.2):

| Label | Meaning |
|---|---|
| **E1** | Primary source inspected |
| **E2** | Derived by me from E1 inputs |
| **E3** | Reported by others |
| **E4** | Hypothesis |

---

## 1. Summary

The four leading models in the handover ranking are DISSENT-G2, DISSENT-G1, DEFER and ANCHOR.

RD-001 found that **none of them has an established effect**. "Enhancement" here therefore cannot mean tuning for Elo. That would repeat the select-the-best-of-noise pattern that produced QREL-FLOW's reversal. Instead, each enhancement does three things:
1. Removes a **defect verified in the source code**, so the engine applies the treatment its design describes.
2. Makes the mechanism **measurable**, with counters, an exact OFF twin and a randomized-admission twin.
3. Gives it a **cheap, decisive kill test** before any games, following the CFA rule: *demonstrate the weakness and the causal recovery before engineering the policy* (`CFA.md` §1; `spec.md` §47).

| Enhanced model | Parent | Verified defect in the parent | Single change | CFA failure class |
|---|---|---|---|---|
| **DISSENT-G3P** ("pure dose") | DISSENT-G1-8c1a28c5 | The intended "+1 ply" relief actually delivers 0, +1 or +2 ply, because the child's hindsight rule reacts to the changed reduction (E2, §4.1) | Report the native reduction to the child, so the relief is exactly +1 ply | F02 excessive reduction (upstream F08 memory) |
| **DISSENT-G3X** ("consistent consumers") | DISSENT-G2-4385c369 | The correction is applied to LMR only. The same main-history penalty still drives Step 15 futility/SEE pruning, so eligible moves can be pruned before relief ever applies (E1/E2, §4.2) | Apply G2's graded relief to the Step 15 pruning-depth estimate as well | F02 + F03 premature pruning |
| **DEFER-G2I** ("isolated ordering") | DEFER-bce8d827 | It is not pure ordering: deferred captures get a higher moveCount, so more LMR and futility pruning. It needed *more* nodes to reach depth 16 (RD-001 B2: 174 positions more vs 137 fewer, p = 0.041) | Every move's LMR/LMP moveCount equals its native-order ordinal; only the search order changes | F01 late discovery |
| **ANCHOR-G2P** ("pure dose + causal audit") | ANCHOR-68f699a3 | Same hindsight-dose defect as DISSENT. Its cutoff counter is not causal. CIA-001 null (−0.02 cp) | Exact +1 ply relief at native depth ≥ 2 (Amendment A1, §4.4). Its scientific gate is randomized admission (CIA-002) before any games. | F02 (upstream F08: misleading TT memory) |

Every model is built as five twins, all sharing one header:

| Twin | Purpose |
|---|---|
| COMP | The competitive build |
| OFF | Must be bench-identical to S000 |
| DIAG | Counters only; must be bench-identical to COMP |
| ADMIT | Randomized admission with a deterministic coin |
| PLACEBO | Same action on random, rate-matched events |

Four counter-only DIAG twins of the frozen parents are also needed. They measure, for the first time, how often DISSENT fires and what dose the parents actually deliver.

**Cost before any games:** about 1–2 hours of builds and well under 1 hour of engine audits (§6). Games start only for models that pass three gates, and at most three models enter the sequential-test protocol already drafted in RD-001 §8.2.

---

## 2. Principles carried over

| Principle | Source | How RD-002 applies it |
|---|---|---|
| Find the weakness before building the fix | `CFA.md` §1, §10; `spec.md` §47 | Gates G1–G3 establish activation, local causal effect and predicate information before any game. |
| One change per arm | `Stockfish2LOBE/CHARTER.md` | Each enhanced model differs from its parent by exactly one change. Its DIAG twin measures the parent's defect directly. |
| OFF / SHAM / CORRECT parity | `spec.md` §20 | OFF ≡ S000, DIAG ≡ COMP, ADMIT(p=1) ≡ COMP and ADMIT(p=0) ≡ OFF, all bench-identical (G0). |
| OFF / PREDICT / RANDOM / ORACLE | `spec.md` §29 | PREDICT is the mechanism's predicate. RANDOM is PLACEBO: rate-matched, same guards and action, seed frozen. No ORACLE is used; it is not deployable. |
| Measure total cost and displacement | `spec.md` §21, §35; CFA-I-003 §6.11 | DIAG counts the extra nodes charged per intervention. ADMIT gives the node cost of treated against withheld events. |
| False-alarm burden | `spec.md` §27 | G3 asks whether predicate-selected events beat random events, not merely whether treated events beat untreated ones. |
| LMR quantization and node-count chaos | CFA-I-002 §5.5, §7; S000 `search.cpp:134`, `:1511` | A small accumulator change can flip a whole ply. `value_draw` and the tie-break read the node counter. **Root divergence is therefore not evidence of benefit**; effects are measured locally and in paired games. |
| Fixed nodes ≠ equal time ≠ equal CPU | CFA-I-003 §6.10 | G5 (equal time, pinned cores) and G6 (200 ms ARM64, `spec.md` §37) are required before any deployment claim. |
| No tuning on evaluation data | `spec.md` §34; RD-001 | The few derived constants (placebo rates) come from a calibration split that never feeds the inference gates (§3.3). |

**One deliberate departure from `spec.md`.** CFA allows "one intervention per root". These four mechanisms are search-wide heuristics that fire thousands of times per search. That is why RD-002 measures local causal effects with *randomized admission over many events* (G2–G3), and uses paired games rather than 48-family referee grading as the primary endpoint. RD-001 §7.2 explains why. Referee grading of root decisions stays as a secondary, attribution measure. **This departure needs the owner's agreement** (§9).

---

## 3. Shared infrastructure

### 3.1 `lobe_rd2.h`

Generalise the existing `lobe_cmra.h` pattern: thread-local state, `reset()` in `iterative_deepening()`, and a stderr report before `bestmove`. Compile modes:

| Macro | Effect |
|---|---|
| `LOBE_RD2_OFF` | Mechanism compiled out. Must be bench-identical to S000 (4,902,906 nodes over 51 positions, every info line equal). |
| `LOBE_RD2_DIAG` | Counters on. Search behaviour identical to COMP. |
| `LOBE_RD2_ADMIT=<p65536>` | Each eligible event is applied only if `coin(key, move, ply, seed) < p`. DIAG counters are split into treated and withheld. |
| `LOBE_RD2_PLACEBO=<rate65536>` | The predicate is replaced by the coin. Guards and action are unchanged. |

**Coin.** `coin = mix64(pos.key() ^ move.raw()·φ64 ^ (ply << 56) ^ SEED) & 0xFFFF`.
- It is deterministic and reproducible, with no RNG state.
- It is safe across threads, and independent of the node count, so it cannot become a timing channel.

**Report format.** One `RD2 k=v …` line per search. **The unit of statistical analysis is the position (search)**, not the event: events inside one search share TT and history state. Per-search counts are therefore enough, and no per-event log is needed.

### 3.2 Build gates (G0)

Reuse `Stockfish2LOBE/experiments/verified_patch.py`: isolated Git root, byte round-trip, perft4 = 197,281, and `bench 32 1 100000 default nodes` signatures. Reuse the `CMRA-QUARTET/build.py` structure. Each model needs:
- COMP ≠ S000 (the mechanism is live)
- OFF ≡ S000
- DIAG ≡ COMP
- ADMIT(p=65536) ≡ COMP
- ADMIT(p=0) ≡ OFF
- PLACEBO(rate 0) ≡ OFF

The ADMIT identities test the coin plumbing end to end before any data is collected. **A failed gate is fixed, never bypassed.**

**Amendment A2 (2026-12-04, before any data).**
- G3X's randomized twins randomize only its single change, the pruning relief (§4.2). Its LMR relief stays as in G2.
- For G3X, therefore, ADMIT(p=0) ≡ PARENT and PLACEBO(rate 0) ≡ PARENT, where PARENT is frozen G2. They are not identical to OFF.
- This was found when the development gate failed against OFF while matching frozen G2 exactly (4,902,972 nodes, all 51 positions).
- Every model also needs PARENT ≡ the frozen parent binary's bench signature (RD-001 B1). That proves each enhanced patch is "parent + one change".

### 3.3 Position set D2 (new)

The CMRA diagnostic set is early-game and material-dense, as the handover itself notes. D2 has 500 positions, deduplicated by FEN4:
- **250 UHO roots**, sampled with a new frozen seed. Exclusions: RD-001's 2,029-root list (`LOBE-Arena/rd001-offline/exclusions-fen4.txt`, sha256 `e52a6138…`), the CIA-124 cohort and the 960 unplayed `cmra-holdout.epd` roots.
- **250 in-game positions** from plies 30–150 of archived RAE/NEXUS/CMRA/FINAL PGNs. These are stratified into 5 bins of non-pawn material, 50 each, so middlegames and endgames are represented.

D2 is split before any engine run:
- **D2-cal (200):** used only to calibrate placebo rates and check counter sanity.
- **D2-test (300):** used for all G1–G3 inference.

Neither part may ever be used as confirmation openings.

### 3.4 Game runner

This is the RD-001 §8.2 runner: fastchess pentanomial GSPRT, fresh UHO cohort with the exclusion list, colour reversal, fingerprints verified before and after each session. It is used from G4 onward only.

---

## 4. Model designs

### 4.1 DISSENT-G3P — pure dose (parent DISSENT-G1-8c1a28c5)

**Defect (E2, from E1 source).** G1 restores one LMR ply (`++d`, NEXUS-QUARTET patch lines 37–39). It then sets `ss->reduction = newDepth - d`. The child reads that value as `priorReduction` (S000 `search.cpp:807`) and applies hindsight (S000:867–870):

```
if (priorReduction >= 3 && !opponentWorsening) depth++;
if (priorReduction >= 2 && depth >= 2 && ss->staticEval + (ss-1)->staticEval > 166) depth--;
```

Working through the cases, with R the native reduction (the guard `d >= 2` ensures `depth >= 2` in the child):

| Native reduction R | Child condition | Child depth, native | Child depth, G1 | Delivered dose |
|---|---|---|---|---|
| 3 | `!opponentWorsening` | d+1 (−1 if eval-sum > 166) | d+1 (−1 if eval-sum > 166) | **0 (no-op)** |
| 3 | `opponentWorsening` | d (−1) | d+1 (−1) | +1 |
| 2 | eval-sum > 166 | d−1 | d+1 | **+2** |
| 2 | eval-sum ≤ 166 | d | d+1 | +1 |
| ≥ 4 | any | (±hindsight) | same hindsight, +1 | +1 |

So G1's "one ply" is a mixture of {0, +1, +2}, determined by position features unrelated to the hypothesis. The same holds for every ±1-ply arm in the series, including ANCHOR, MIRROR, END and REDUCE.

**Change (one line, on top of the frozen G1 patch):**

```cpp
Depth d = std::max(1, std::min(newDepth - r / 1024, newDepth + 2)) + PvNode;
const Depth dNative = d;                                   // RD-002
if (contextualDissent && d >= 2 && d < newDepth)
    ++d;
ss->reduction = newDepth - dNative;  // RD-002: child hindsight sees the native reduction ⇒ relief is exactly +1
```

`ss->reduction` is read only at S000:807 (E1, grep-verified). The change therefore affects nothing except the child's hindsight.

**Counters (DIAG; also built as a counter-only twin of frozen G1):**
- events eligible and applied
- R bucket {1, 2, 3, ≥4}
- the child's `opponentWorsening` and eval-sum > 166 flags, which give the delivered dose under G1 rules {0, +1, +2}
- whether G2's boundary rule would also have fired (quantifies G2 ⊂ G1)
- reduced search value > alpha
- re-search triggered
- move became `bestMove` at the node
- move caused a beta cutoff
- nodes charged

**Predictions.**

| Hypothesis | Prediction |
|---|---|
| H-D1 (the contextual signal identifies under-searched moves) | G3P's local effect per event ≥ G1's, and predicate events beat placebo events (G3) |
| H-D2 (budget artefact) | Placebo events ≈ predicate events |
| H-D3 (noise) | No local effect (G2 fails) |

**Placebo:** same guards, same pure +1 action, predicate replaced by the coin. The rate is G3P-DIAG's applied ÷ guard-pass on D2-cal.

**Role:** primary DISSENT successor. RD-001 keeps frozen G1 as the CONF-A primary; G3P is its corrected-dose counterpart.

### 4.2 DISSENT-G3X — consistent consumers (parent DISSENT-G2-4385c369)

**Two facts about the parent.**

1. **G2's boundary rule is arithmetically the same as subtracting its relief from the accumulator (E2).**
   - G2 relieves only when `d < newDepth`, so r ≥ 1024. With relief ≤ 1024, (r − relief) ≥ 0, so C++ truncation equals floor.
   - G2's test `(r − relief)/1024 < r/1024` is then exactly the condition for `newDepth − (r − relief)/1024 = d + 1`.
   - So G2 behaves like `r -= relief` (512–1024 units, scaled by the recent-history sum), restricted to its guards.
   - **A "continuous" re-expression of G2 would therefore be the same engine**, and RD-002 does not propose one.
   - G2's distinct content relative to G1 is only *graded strength*: relief probability rises with the recent-history sum.
2. **The correction reaches only one of three history consumers (E1).**
   - Continuation history is read by ordering (P01), Step 15 pruning (P03) and LMR (P04) (CFA-I-002 §5.2–5.5).
   - Step 15 computes `lmrDepth = newDepth − r/1024 + history/lmrDivisor`, with `history = cont0 + cont1 + pawn + 69·main/32` (S000:1173, 1200–1211). Main history dominates this sum in exactly the way DISSENT says is misleading.
   - Eligible moves can therefore be futility- or SEE-pruned at Step 15 and never reach LMR, where relief would apply.
   - If H-D1 is true, main history is misleading at the pruning consumer too.

**Change (on top of the frozen G2 patch; LMR behaviour byte-equal to G2):**

```cpp
// before Step 15, from the same three history reads (cheap):
// G2 predicate except extension==0 (not yet known; Step 16 follows). The predicate's statScore<=0 term
// is the native statScore arithmetic evaluated early on the same reads; ss->statScore itself is not written here.
const bool dissentPrune = /* ... */;
const int  pruneRelief  = dissentPrune ? 512 + std::min(512, (recent0 + recent1 - 2048) / 8) : 0;
...
int lmrDepth = newDepth - (r - pruneRelief) / 1024;      // was: newDepth - r / 1024
```

Captures and checks never satisfy the predicate, so only the quiet branch is affected. The guards available before Step 15 are all of G2's except `extension == 0`: `givesCheck` is set at S000:1150, while Step 16 begins at S000:1234.

**Counters.**
- Pruning-stage eligibility.
- **Exact pruning rescues.** For each eligible move, DIAG evaluates both the native and the relieved futility/SEE conditions. This is pure arithmetic, with no search. It records whether native would have pruned and relieved does not — an exact, zero-cost local counterfactual of the "first consequential decision" kind (CFA-I-002 §6.2).
- Rescued moves that later raise alpha or become best.
- All G2 counters.

**ADMIT design.** The coin randomizes *only the pruning relief*; LMR relief stays as in G2. This isolates exactly the one change.

**Predictions.**
- H-D1: rescued moves raise alpha more often than random rescued moves (G3).
- H-D2: no difference from placebo.
- Mechanical risk: more nodes per decision. ADMIT measures the cost directly.

**Role:** the G2 lineage's successor. It replaces any further boundary or relief-formula variants (GRADIENT already tested one: −4.3).

### 4.3 DEFER-G2I — isolated ordering (parent DEFER-bce8d827)

**Defect (E1/E2).** DEFER moves routine exchanges out of GOOD_CAPTURE into a DEFERRED_CAPTURE stage after good quiets (RAE patch, movepick hunks). The search then sees different move counts:
- The deferred capture gets a higher moveCount. That gives it a larger base reduction `reductions[moveCount]` (S000:1157, 1886), partly offset by `r -= moveCount*65` (1323). A larger r means a lower `lmrDepth` (1173), which makes capture futility pruning more likely (1183–1187).
- Quiets emitted while a capture is pending get a *lower* moveCount than natively, so less LMR and later move-count pruning (1169).

DEFER is therefore "ordering + soft REDUCE on exchanges + soft relief on quiets". RD-001 B2 found it needed more nodes to reach depth 16 (ratio 1.019 [0.983, 1.056]; 174 vs 137 positions). The efficiency reading is unsupported in its current form.

**Change:** keep DEFER's emission order, but make every consumer of moveCount in the node use the move's **native-order ordinal**. The consumers are `reduction()` (1157), LMP (1169), `r -= moveCount*65` (1323), the LMR gate `moveCount > 1` (1362) and `ss->moveCount` (1137).
- **Non-deferred moves:** native ordinal = actual moveCount + (number of deferred captures still pending). The picker exposes `pendingDeferred()`.
- **A deferred capture:** native ordinal = the ordinal it held when it was deferred, recorded in a small FIFO. By my reading of the patch (E2), captures are swapped into the bad-capture buffer in deferral order and emitted in that same order by the DEFERRED_CAPTURE `select`. DIAG must assert this rather than assume it.
- **Mapping detail:** moveCount counts legal moves only, while `routine_exchange()` already requires `pos.legal(m)`. The search therefore keeps the mapping, not the picker.

**Verification specific to G2I:**
- (a) Bookkeeping on with deferral disabled ⇒ native ordinal ≡ moveCount at every node (assert in DIAG), and bench ≡ S000.
- (b) An offline replay unit test on D2-cal confirms that, at nodes where S000 and G2I emit the same move set, each move's native ordinal equals its S000 moveCount.

**Counters:**
- deferrals per node and deferred captures emitted
- cutoffs by a promoted quiet while a deferral is pending (the hypothesised gain)
- cutoffs by the deferred capture after quiets were tried (the hypothesised waste)
- the node's cutoff index
- nodes spent per node that contains an eligible exchange

**ADMIT:** the coin decides defer or not for each routine exchange, with ISO on. **Primary local endpoint:** nodes spent until the node resolves, among nodes with at least one eligible exchange, with no fall in the cutoff rate.

**PLACEBO:** defer a coin-selected subset of *non-routine* SEE-passing captures at DEFER's measured rate. This tests whether the routine-exchange predicate matters.

**Kill test first (cheap).** Repeat RD-001 B2 on D2-test with G2I. If nodes-to-depth is not below S000's (the geometric-mean ratio's CI upper bound must be < 1.00 at depth 16), **the ordering hypothesis is falsified and the DEFER lineage stops** without games.

### 4.4 ANCHOR-G2P — pure dose plus causal audit (parent ANCHOR-68f699a3)

**Defects.**
- (a) **Hindsight dose (E2).** Identical to §4.1. ANCHOR's unconditional `++d` (CMRA patch lines 56–64) has the same {0, +1, +2} delivered dose.
- (b) **Non-causal yield (E1).** The 12.23% cutoff yield counts `value >= beta` after relief. Native search already re-searches every reduced fail-high at full depth (S000:1375–1387). Only nodes where the native reduced search would have failed low can benefit.
- (c) **Weak prior evidence.**
  - CIA-001: −0.02 cp [−2.3, +2.3] (E3, owner's RESULTS.md).
  - Precedent E018-A: 0 of 48 holdout decisions changed (E3).

**Change:** the same one-line dose purity as §4.1, `ss->reduction = newDepth - dNative`, in ANCHOR's LMR block.

**Amendment A1 (2026-12-03, before any data).** The `test_rd2.cpp` dose tests show that pure reporting delivers exactly +1 ply only when the native reduced depth is ≥ 2. ANCHOR's guard allows native depth 1, and there the child's hindsight `depth >= 2` guard absorbs the relief (dose 0) in 12 of 48 state combinations.
- ANCHOR's guard is kept unchanged, to respect the one-change rule.
- G2P's dose is therefore exactly +1 for events at native depth ≥ 2, and in {0, +1} at native depth 1.
- DIAG reports the depth-1 share.
- DISSENT (guard d ≥ 2) is unaffected.

**Scientific gate.** ANCHOR's go/no-go decision is ADMIT (CIA-002 randomized admission), not games:
- The coin is applied for each qualified alternative after a TT-move fail-low.
- Outcomes are compared between treated and withheld events: whether value > alpha, whether the move became best, whether it cut off, and nodes.
- The withheld group *is* the "would native have found it anyway?" counterfactual, in aggregate, without forking search state.

**Predictability step (CFA Gate 4, conditional on passing G2/G3).** From ADMIT logs on D2-cal only, test a preregistered short list of pre-decision features:
- the TT depth deficit `depth − ttData.depth`
- TT bound type
- `cutNode`
- statScore magnitude
- moveCount

If one feature discriminates beneficial events, a frozen **ANCHOR-G3** predicate is defined, then validated on D2-test and a fresh set. This is precisely `spec.md` §§23–30. **Features must be available before the decision** (`spec.md` §24).

**Role:** the lowest prior of the four. It enters games only after passing G2 and G3.

---

## 5. Gates and kill criteria (frozen before any data)

| Gate | Corresponds to | Question | Test | Pass | Fail ⇒ |
|---|---|---|---|---|---|
| **G0** | spec §17, §20 | Is the build exactly what it claims? | §3.2 identities; perft; round-trip | All identities hold | Fix; never bypass |
| **G1** | spec §47 gate 1 analogue | Does it fire as designed, with the intended dose? | DIAG on D2-test at 100K and 1M | ≥ 100 applications and ≥ 5% of positions activated at each budget (CMRA rule). G3P: 100% of classified applications deliver dose +1. G2P: 100% of applications with native depth ≥ 2 deliver dose +1, and the depth-1 share is reported (Amendment A1). G2I: ordinal identity holds. | Inactive or wrong dose ⇒ fix build or archive |
| **G2** | C3; spec §47 gate 3 | Does the intervention change local outcomes in the predicted direction? | ADMIT p = ½ on D2-test, both budgets. Cluster bootstrap over positions. | Primary endpoint in the predicted direction, CI excluding 0 at **both** budgets, intervals at 98.75% (Bonferroni over 4 models). Endpoints: ΔP(best at node) for DISSENT/ANCHOR; Δnodes-to-resolution for DEFER; ΔP(pruned) and ΔP(raise \| rescued) for G3X. | **Archive** the mechanism (C3 not reached) |
| **G3** | spec §27, §29 | Does the predicate select better events than chance? | Same endpoint: predicate events (ADMIT) against PLACEBO events (PLACEBO built with ADMIT counters) | Predicate effect − placebo effect > 0, CI excluding 0 | Predicate uninformative ⇒ no games. Record as consistent with a budget artefact (H-D2). |
| **G4** | RD-001 §8.2 stage 1 | Does it improve play at fixed nodes? | GSPRT vs S000: 100K nodes, elo0 = 0, elo1 = 5, α = 0.0167, β = 0.05; ≤ 3 candidates, cap 40,000 games | H1 accepted | Stop that model. No retune, no re-run. |
| **G5** | RD-001 §8.2 stage 2; CFA-I-003 §6.10 | Does it survive more budget and equal time? | (a) 400K-node GSPRT, or 1M nodes as fixed sample. (b) 10+0.1 equal time, P-cores pinned, ≤ 8 concurrent, NPS parity recorded. | Both pass | No claim beyond fixed nodes |
| **G6** | spec §37, §36 | Is it viable at 200 ms on the target device? | ARM64, 200 ms per root, 48 fresh families × 3 paired repetitions; median overhead ≤ 3%, p95 ≤ 10% | spec §37 criteria | Do not deploy |
| **G7** | spec §38 | Do better decisions translate into strength? | Paired equal-time tournament on fresh openings, predefined stopping | Pass | — |

**Preregistered conditional rules.** These are written now so they cannot be invented after seeing results.
1. **If frozen DISSENT-G1 fails RD-001 CONF-A** (H0 accepted), G3P may still enter G4 only if all three hold:
   - (i) G1-DIAG shows that ≥ 20% of G1's applications delivered dose 0 or +2; that is, the dose defect was material.
   - (ii) G3P passes G2 and G3.
   - (iii) The owner approves separately.

   Otherwise the DISSENT lineage is archived.
2. **A model that passes G4 but fails G5** is reported as a *fixed-node, budget-specific* effect. No intelligence-per-cycle claim is made.
3. **No pooling** across models, generations, budgets or stages. **No combination engine** (TRINITY-style) before at least one single model passes G5.

---

## 6. Sequence, compute and decision points

| Step | Content | Engine compute | Wall time (12 workers) | Approval |
|---|---|---|---|---|
| A | `lobe_rd2.h`; 4 parent DIAG twins; 4 models × {COMP, OFF, DIAG, ADMIT, PLACEBO} = 24 builds; G0 | Benches only | ~1–2 h of builds | **Requested now** |
| B | D2 construction (offline); G1 on 8 DIAG builds × 300 D2-test positions × {100K, 1M} ≈ 2.6B nodes | ~2.5–4 CPU-h | ~15–30 min (CIA-001 measured 3.8–4.1M nps aggregate) | **Requested now** |
| C | Placebo-rate calibration on D2-cal (≈ 0.9B nodes); G2 and G3 on 4 ADMIT + 4 PLACEBO builds × D2-test (≈ 2.6B); DEFER B2 kill test (< 0.1B) | ~3–5 CPU-h | ~20–40 min | **Requested now** |
| D | G4 GSPRT for ≤ 3 survivors | 30–65 CPU-h each (RD-001 §4.6) | 3–6 h each | Separate approval |
| E | G5 scaling + equal time | 400K: ~4× G4; equal time ~11 h each | days | Separate approval |
| F | G6 ARM64 200 ms | device | — | Separate approval; needs a device |
| G | G7 tournament | — | — | Separate approval |

Steps A–C need no games and together take roughly a working afternoon. They answer the questions that determine whether any game compute is justified:
- Did the parents deliver the dose they claimed?
- Does each mechanism have a local causal effect?
- Does its predicate beat chance?

**Running in parallel.** RD-001 CONF-A (frozen DISSENT-G1 against S000) can run alongside Steps A–C: it uses game workers, while A–C use short audits. Recommendation: **start CONF-A only after Step A's builds finish**, so the two workloads never share CPU with builds.

---

## 7. Excluded on purpose

| Excluded | Why |
|---|---|
| Coefficient or threshold tuning of any parent | It would turn discovery noise into "improvements". The two derived constants (placebo rates) come from D2-cal and are frozen before D2-test. |
| A continuous re-expression of DISSENT-G2 | Arithmetically equivalent to G2 (§4.2) |
| MIRROR, GRADIENT, CONTEXT, PRISM, SENTINEL, RESERVE successors | Duplicates of the DISSENT predicate or within noise (RD-001 §5.2). SENTINEL changed 0 of 376 root moves in RD-001 B3. |
| CREDIT-N/L/R, REBOUND successors | RD-001 §6.4 and §6.6 conditions are not met |
| Combinations | Premature (§5, rule 3) |
| Any change to evaluation, network or time management | Outside these mechanisms |

---

## 8. Risks and limitations

- **ADMIT local effects are biased toward zero.** Treated and withheld events share TT and history inside one search. A *positive* G2 result is therefore conservative. A null at very large event counts is informative, but not proof that the effect is zero.
- **"Became best at the node" is a proxy.** A local improvement does not guarantee a better root decision; that is why G4 and later exist. A *missing* local effect, however, is strong evidence against a decision-level effect.
- **The dose-purity fix changes the child's hindsight input.** That is the intended treatment definition: exactly +1 ply over native. It is still a modelling choice. The DIAG twins of G1 and ANCHOR quantify how different the parents really were.
- **G2I's native-ordinal mapping is the most complex change.** Its two verification tests (§4.3) must pass before G1.
- **D2 game positions come from earlier tournaments.** Using them for diagnostics is harmless, but they must never become openings.
- **CFA departure.** These mechanisms are not one-per-root CFA interventions (§2). If the owner prefers strict CFA sequencing, Steps A–C still apply, but G4 waits for referee-graded G3 evidence on 48 families (`spec.md` §§33–34).
- **The evidence base is mostly E2 code reasoning plus RD-001's E1/E2 measurements.** The dose distributions in §4.1 are derived, not measured. Measuring them is Step B's first job.

---

## 9. Approvals requested

1. **Scoped exception to the CFA architecture freeze:** the 24 builds in Step A only, competitive binaries included. No source change outside these patches; S000 untouched.
2. **Steps B and C:** under 10 CPU-hours (about 1 hour wall) of DIAG/ADMIT audits on D2. No games.
3. **The CFA departure in §2:** paired games as the primary decision endpoint for search-wide mechanisms.
4. **The CONF-A timing decision** (§6).
5. **Confirm the model list.** I read "top 4" as the handover ranking: DISSENT-G2, DISSENT-G1, DEFER, ANCHOR. If you meant four *distinct* mechanisms, the fifth-ranked arm (RESERVE-G1, +13.0) would replace one DISSENT successor. RD-001 found RESERVE flipped sign between generations, so I do not recommend it.

Steps D–G each need separate approval when their predecessors pass.

---

## 10. Decision record

**2026-12-03, owner decisions:**
1. **The previous independent auditor has been removed.** The Research Director now sets the research rules. CFA-I-003's "native architecture modification: NOT AUTHORIZED" no longer applies to RD-002. Steps A–C are authorized.
2. **The §2 departure is accepted:** paired games are the primary decision endpoint for search-wide mechanisms. Referee grading is secondary.
3. **CONF-A timing:** the owner asked for an explanation; the start is pending the owner's go. Fixed-node results are deterministic, so running CONF-A alongside Steps A–C cannot change outcomes, only speed.
4. **Model list confirmed:** DISSENT-G3P, DISSENT-G3X, DEFER-G2I, ANCHOR-G2P.

**2026-12-04, owner decision: scope containment.**
- Competitive evidence comes first.
- Build v1 and its mechanical gates are complete: 29 builds, 40 identity gates, all passed.
- The four enhanced COMP binaries go **directly to the SPRT arena** against S000, *bypassing G1–G3 by owner decision*. Their results are therefore competitive evidence only. Mechanism attribution waits until a result needs explaining.
- CONF-A (frozen DISSENT-G1) is prepared now.
- The arena family has five hypotheses (CONF-A plus four), so α = 0.01 each by Bonferroni, β = 0.05, elo0/elo1 = 0/5 logistic.
- The draft α = 0.0167 in RD-001 §8.2 was never frozen. It is superseded by `experiments/ARENA/arena-spec-v1.json`, which is frozen before any game.
- The R1/R1.1 amendments and the D2 diagnostics are **deferred**: documented, not implemented. No further methodological expansion is authorized.
- The built diagnostic twins are preserved in `LOBE-Arena/rd002-build-v1`.

**2026-12-04, owner decision: screen rule.** Made at 239 games of CONF-A, on grounds of diminishing returns, not on the interim result.
- Every arena match ends after its first 720 opening pairs (1,440 games) in the frozen order, or earlier at an SPRT decision.
- Measured per-pair SD 137 Elo, so the 95% CI is about ±10 Elo.
- Pass: 95% lower bound > 0, which leads to equal-time confirmation. Sensitivity: 16% at a true +5 Elo, 84% at +15.
- Implemented as `ARENA/Stop-AtPairs.ps1` and `Run-Arena.ps1 -MaxPairs` (default 720). The frozen spec v1 is unchanged.
- **Revised the same day by the owner to 700 pairs (1,400 games), before any enhanced-engine game.** About ±10.2 Elo at the measured SD.
- The four enhanced engines run concurrently (`Run-Parallel.ps1`), 12 workers in total (3 each). The scoreboard refreshes every 10 games.
- CONF-A was stopped manually at 772 games (385 pairs). Under both pre-declared rules that is interim: the SPRT is undecided, and the 700-pair screen is at 385 of 700.

**2026-12-04 13:53, owner decision: screen-rule amendment and a three-stage pipeline.**

**When it was made.** After the owner's two deep-research reviews (fishtest prior art; STC/LTC scaling), and before any final screen result:
- SF20 QUINTET screen: 1,748 of 7,000 games, running.
- SF19 arena matches: paused at about 580–600 games each, interim and undecided.
- CONF-A: paused at 772 games.

**Basis.**
- Accepted Stockfish search patches are typically worth +1 to +3 Elo.
- A 700-pair screen at 100K nodes resolves about ±10 Elo, so "the interval contains 0" can't tell a +2 Elo patch from a null one.
- 100K-node results may not transfer to longer searches.
- Observed screen gains are inflated by selection and must be shrunk.

**Amended rule, for all screens (SF19 arena, QUINTET, DISCOVERY-8):**
- **Archive** only when the 95% upper bound is below 0 (clearly harmful), or the engine fails its mechanical or activation checks.
- **Otherwise the engine is eligible for Stage 2.** Choose 2–4 finalists by:
  - the shrunken estimate (normal prior, mean 0 and SD 2 Elo, also reported at SD 5);
  - mechanism plausibility, favouring likely positive scalers (NOVELTY, CALIBRATION, FORESIGHT, ANCHOR).
- **A 95% lower bound above 0 no longer counts as "likely better" on its own.** It is shrunk and goes to Stage 2 like the others.

**Pipeline:**
- **Stage 1:** 100K nodes per move, 700 pairs (1,400 games) per engine. A functional and large-effect screen.
- **Stage 2:** 500K–1M nodes per move, about 20,000 games per finalist (about ±2.4 Elo). Runs on the cloud, each run approved separately: about $15–30 per engine on G8 96x48.
- **Stage 3:** real time controls (60+0.6, longer for scalers) for anything that passes Stage 2.

**Supersedes** the screen-rule bullet "Pass: 95% lower bound > 0 → equal-time confirmation" above and the "Interval contains 0 → archive as screened" row in `experiments/ARENA/README.md`. The earlier text stays as the record of what was originally frozen.

### Research rules now in force (RD-R1)

1. **Owner authority and `CLAUDE.md` are unchanged.**
   - No GitHub writes or commits by the Research Director.
   - Game batches (G4 and later, and CONF-A) need the owner's go.
   - Builds and DIAG/ADMIT audits inside an approved step do not.
2. **Code standard.** The audit role now sits with the Research Director, so it is enforced mechanically:
   - Every patch applies to pinned S000 through the `verified_patch.py` round-trip.
   - Every twin passes the §3.2 bench identities.
   - Helper arithmetic has compiled unit tests.
   - Builds use the established flags, and warnings are reviewed.
   - Evidence scripts fail loudly on any self-check mismatch.
   - Untested code is never used to produce evidence.
3. **Evidence.**
   - Every claim carries an E1–E4 label and a file or script source.
   - Fixtures and mocks are marked.
   - Negative results are archived, never deleted.
4. **Gates are frozen before data.** §5 changes only through a dated amendment, written before any affected data is collected.
5. **One change per arm.** No pooling, and no combinations before a single model passes G5.

---

## 11. Revision R1 (2026-12-04): response to the consolidated peer review

**Collection status.** No D2 evidence has been collected. Only build-gate benches have run.
- These amendments supersede the items they name. Earlier text is kept unchanged as the record of what was originally frozen.
- The full reasoning, including where I disagree, is in `RD-002-R1-response-to-peer-review.md`.
- Build `rd002-build-v1` checks only the pre-R1 patches. Inference uses `rd002-build-v2`.

| Amendment | Supersedes | Change |
|---|---|---|
| **A2 (extended)** | §3.2 | Per-model parity and treatment matrix (GLOBAL-OFF ≡ S000; INCREMENTAL-OFF ≡ frozen parent; ADMIT unit and its p=0 and p=1 identities). New twins: G3X-P10 (`LOBE_RD2_NO_LMR`) and G2I-ADMIT-ISO (`LOBE_RD2_ADMIT_ISO`). 31 builds. |
| **A3** | §1, §4.1, §4.4 wording | "Defect" becomes "unintended architectural interaction". "Pure +1" means the immediate post-hindsight child-depth difference only. New counters: `unclassified`, `research_t` / `research_w`. |
| **A4** | §8 interference bullet | The claim that bias runs toward zero is withdrawn. Estimand: local effect under the p-mixed policy. Policy dose-response at p ∈ {0, ¼, ½, ¾, 1} added to Step C, with an interference diagnostic (local effect against p). |
| **A5** | §3.3, §4 placebo text | Placebo rates stratified on depth × native reduction × ordinal × node type (+ phase tercile for DISSENT and G3X), with empty cells merged hierarchically. DEFER and ANCHOR use depth × node type. Rates and table hash frozen on D2-cal. The unstratified placebo is kept as secondary. ADMIT/PLACEBO coin semantics documented. |
| **A6** | §5 fail column | Four outcome classes: mechanical, mechanistic, computational, competitive. G2/G3 failures mean "mechanism not supported". Exception pathway E: at most 1 proxy-failed model may enter G4, with owner approval and inside the 3-hypothesis Bonferroni family. |
| **A7** | §3.3, §5 G2/G3, §6 | D2 = 1,200 positions (cal 300 / test 900); in-game positions capped at 2 per source game and clustered by game. 100K is the primary G2/G3 budget; 1M runs on 300 test positions as a sign check. New D2-DEFER cohort: 3,000 positions screened for eligibility only. Frozen primary endpoints and minimum meaningful effects. G2 passes only if the 98.75% cluster CI excludes 0 and the point estimate reaches the minimum effect. Sampled event trace (`SEED_TRACE`, 1/64, ≤ 200 lines per search). |
| **A8** | §4.2 | G3X factorial P00/P01/P10/P11 on D2. Rescue funnel and `ext_mismatch` counters. Rescue outcomes reported unconditionally (ITT) and conditionally, with rescue-rate balance shown. |
| **A9** | §4.3 | G2I is redefined as an ordering intervention that controls ordinal-dependent heuristics. New counters `lmp_excess` and `fifo_fallback` (any fallback fails G1) and `multi_defer_nodes`. Targeted unit positions for the §5 review cases. |
| **A10** | §9 | Non-binding independent review at five transitions. |
| **A11** (R1.1) | A5 | Placebo relief magnitude matches the predicate's *distribution*: G3X relief drawn from a frozen 16-quantile D2-cal table by `SEED_RELIEF`. Delivered-dose distributions are reported for predicate and placebo events side by side. New counters `prune_depth_changed_t` / `_w`. |
| **A12** (R1.1) | A4 | The interference diagnostic is restated as a one-directional test of dependence on others' assignments: it does not identify the mechanism, and constancy does not prove there is none. Stratum composition is reported at each p. Treated sets are nested across p (thresholded coin). |
| **A13** (R1.1) | A7 | D2-DEFER is screened until 1,500 contributing positions are reached (frozen order; eligibility-only stopping), so that MDE ≤ 10%. For every model, the D2-test size is set from D2-cal nuisance variance so that MDE ≤ MME at 80% power; D2-cal effects feed no gate. A model still underpowered is reported as *underpowered*, not as pass or fail. |
| **A14** (R1.1) | A7 | Computational return is a mandatory report, not a gate: move-level (cut/nodes ratio, nodes per cutoff), node-level (nodes with exactly one eligible event) and policy-level (depth and divergence against p). |
| **A15** (R1.1) | A7 | The cal/test split is made by cluster (source game + tournament opening root). UHO roots are independent clusters (limitation stated). D2 UHO roots exclude every source-game opening root. |
| **A16** (R1.1) | §3.1, A7 | Completed-event denominators: `done_t` / `done_w`; `aborted = applied − done` is reported. Also `lmp_excess_cut` / `_best`, and G3X outcomes for all eligible events (ITT). |

**Revised compute for Steps B and C:** about 17 CPU-hours (about 19.6 billion nodes; previously under 10). Owner confirmation is requested; a reviewer's recommendation does not count as one.
