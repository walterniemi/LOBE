# RD-002-R1 — Research Director's response to the consolidated peer review

**Date:** 2026-12-04
**Responds to:** "RD-002 — Consolidated Scientific Peer Review and Proposed Amendments"
**Effect:**
- The accepted changes are recorded as dated amendments in `RD-002-enhancement-plan.md` §11 (Revision R1).
- **No D2 evidence has been collected.** Every change therefore precedes the data it governs.
- The only engine runs so far are build-gate benches (51 standard positions): development artefacts, not inference data.
- Build `rd002-build-v1` was started before the review. It continues as a G0 check of the pre-review patches. Inference will use `rd002-build-v2`, which implements this revision.

## Summary of positions

| Item | Position | Main consequence |
|---|---|---|
| §2 Global versus incremental parity | **Agree; already partly adopted** (A2, found by a failing gate) | Per-model parity matrix. G2I gains an incremental ISO-randomization twin. Incremental purity randomization for G3P/G2P is declined, with reasons. |
| §3 A3 Pure restoration | **Agree on wording and measurements; partial on framing** | "Unintended interaction", not "defect". The term "pure +1" is defined narrowly. Re-search and exit counters added. |
| §4 G3X consumers, factorial | **Agree** | P10 twin (pruning relief only) added. Rescue funnel and extension-mismatch counters added. |
| §4/§7 Conditioning on rescue | **Partial disagreement** | Rescue status is computed before treatment, but interference can still shift it. Both conditional and unconditional results will be reported. |
| §5 G2I definition and tests | **Agree, and the review exposed a real gap** | Two divergences from native behaviour found and now instrumented: move-count-pruning excess and silent ordinal fallback |
| §6 A4 Interference | **Agree. I was wrong** about the direction of bias. | Estimand renamed. Policy-level dose-response p ∈ {0, ¼, ½, ¾, 1} added. Interference diagnostic added. |
| §7 A5 Placebo matching | **Agree, with one design caution** | Stratified rates on depth, native reduction, ordinal and node type. Matching on reduction is chosen deliberately (see below). |
| §8 A6 Failure taxonomy | **Agree** | Four outcome classes. A one-model exception pathway is defined now. |
| §9 A7 Statistics | **Agree, and the power analysis changes the design** | D2 enlarged. 100K becomes the primary inference budget. A dedicated DEFER cohort. Sampled event trace. Endpoints and minimum meaningful effects fixed. |
| §10 Independent review | **Agree** | Five review checkpoints, without veto |
| §11 CONF-A independence | **Agree** | Unchanged. Equal-time runs are isolated from other workloads. |

---

## §2 — Global versus incremental parity

**Position: agree.** I found the same inconsistency during development, when the G3X gate "ADMIT(p=0) ≡ S000" failed. The failing build matched frozen G2 exactly (4,902,972 nodes, all 51 positions). The fix is Amendment A2 (2026-12-04), implemented in `RD-002/build.py`.

The review is right that each model needs an explicit matrix. The three questions it lists are distinct and must not be mixed:
- Q1: parent against S000
- Q2: enhancement against parent
- Q3: enhanced model against S000

**Parity and treatment matrix (frozen for build v2):**

| Model | GLOBAL-OFF (≡ S000) | INCREMENTAL-OFF (≡ frozen parent) | Randomized unit (ADMIT) | ADMIT p=0 ≡ | ADMIT p=1 ≡ | Extra twins |
|---|---|---|---|---|---|---|
| DISSENT-G3P | OFF | PARENT ≡ G1 `8c1a28c5` | DISSENT relief event (global) | S000 | COMP | — |
| DISSENT-G3X | OFF | PARENT ≡ G2 `4385c369` | pruning relief only (incremental) | G2 | COMP | **P10**: pruning relief without G2's LMR relief |
| DEFER-G2I | OFF | PARENT ≡ DEFER `bce8d827` | node deferral (global) | S000 | COMP | **ADMIT-ISO**: deferral on, ISO randomized per node (incremental) |
| ANCHOR-G2P | OFF | PARENT ≡ ANCHOR `68f699a3` | ANCHOR relief event (global) | S000 | COMP | — |

**Implementation.**
- Add two compile modes: `LOBE_RD2_NO_LMR` (G3X only) and `LOBE_RD2_ADMIT_ISO` (G2I only).
- Add their identities to the builder:
  - P10 differs from COMP and OFF, and records zero G2 LMR applications.
  - ADMIT-ISO at p=1 ≡ COMP.
  - ADMIT-ISO at p=0 ≡ PARENT.

**Declined: incremental purity randomization for G3P and G2P.**
- Purification changes the delivered treatment only on events where the parent's dose was not +1. On the bench that was 7.3% of DISSENT-G1's events and 18.4% of ANCHOR's (PARENT-DIAG classification).
- A per-event coin over the reporting rule would therefore estimate an effect on a small, already-identified subset, with low power.
- Q2 for these two models is better answered at the policy level: COMP against PARENT on identical roots (the §6 dose-response design). The PARENT-DIAG dose distribution on D2 shows whether the question is material.
- I will revisit this if D2 shows ≥ 20% non-+1 doses, the same threshold as RD-002 §5 rule 1.

**Cost:** two more builds (31 in total).

**Limitation:** Q1 for G3X's parent (G2 against S000) and for the other parents is answered only by CONF-A (G1) or by future tests, not by RD-002.

## §3 — Amendment A3: defining "pure" restoration

**Position: agree on wording and measurements; partial on framing.**

**Wording.** I accept "unintended architectural interaction". Calling it a defect claimed a cost that has not been shown. Native hindsight may well help DISSENT.

**Framing.** The interaction is still more than a control nicety. The delivered dose depends on `opponentWorsening` and the child-plus-parent eval sum. Those variables are unrelated to the hypothesis, so the parent's treatment is confounded with position features. That is a reason to measure it, not evidence that it hurts.

**Definition (adopted).** "Pure +1" means exactly this: *the child's depth immediately after the native hindsight adjustment is one more than it would have been under native reduction, given the same child state.* It says nothing about the depth of the subtree, which extensions, re-searches and pruning still shape.
- The header's `dose()` already implements this definition and is unit-tested.
- The 12-case depth-1 exception (Amendment A1) stands.

**Measurements.** The review lists six. What is already recorded and what is added:

| Requested measurement | Status |
|---|---|
| Native requested depth; experimental requested depth; reported reduction | Recorded per event (dNative, d, R) and classified into dose classes. Raw values go into the sampled trace (§9). |
| Child depth after hindsight | Computed by `classify()` under both the active and the parent rule |
| Child exits before hindsight | **Added:** `unclassified` = applied − classified. On the bench: 568 of 55,011 G1 events, 1.0%. |
| Re-searches and extensions | **Added:** `research_t` / `research_w` (reduced search > alpha triggers the full-depth re-search) |
| Computational expenditure | `nodes_t` / `nodes_w` per event (re-searches included) |

**Parent dose distributions first.** Agreed, and already partly in hand. Bench PARENT-DIAG classification:

| Parent | Dose 0 | Dose +1 | Dose +2 |
|---|---|---|---|
| G1 | 1.8% | 92.7% | 5.5% |
| ANCHOR | 15.7% | 81.6% | 2.7% |

ANCHOR also has 37% of its applications at native depth 1. These are development measurements; the D2 values are authoritative.

## §4 — DISSENT-G3X

**Position: agree.** Extending relief into Step 15 is a new intervention, not a restatement. RD-002 says so, and the factorial makes the decomposition explicit.

**Factorial.**

| Policy | Pruning relief | LMR relief | Build |
|---|---|---|---|
| P00 | off | off | OFF (≡ S000) |
| P01 | off | on | PARENT (≡ G2) |
| P10 | on | off | **new** `LOBE_RD2_NO_LMR` |
| P11 | on | on | COMP |

All four policies run on D2 in Step C (mechanistic identification). None enters games by default.

**The rescue funnel (counters).**

| Stage | Counter |
|---|---|
| Pruning-eligible (guard) | `guard` |
| Predicate true | `eligible` |
| Native would prune, relieved would not | `rescue_t` / `rescue_w` |
| Rescued and searched | `rescue_t` (treated rescues are searched by construction) |
| Raised alpha / cut off | `cut_t` (at non-PV null-window nodes raise ≡ cut) |
| Became the node's best move | `best_t` |
| Entered the root PV | **Not measured.** Attributing a non-root event to the final root PV needs lineage tracking that RD-002 does not have (CFA-I-002 §14). I am recording this as a limitation rather than estimating it badly. |
| Nodes spent | `nodes_t` |
| Displacement | Node-level spend at nodes containing ≥ 1 eligible event, treated against withheld (added: `node_nodes_*` reused for G3X) |

**Exactness.** I accept the correction: the counterfactual is exact *for the arithmetic pruning decision at the observed state*, not for the trajectory that follows. RD-002 §4.2 will say so.

**Extension mismatch.** Agree it must be instrumented. **Added:** `ext_mismatch` counts pruning-relieved moves that later receive `extension != 0` and would therefore fail G2's LMR guard.

**Conditioning on rescue: partial disagreement, with data.**
- Rescue status is computed for treated and withheld events alike, from the state *before* this event's treatment (both prune decisions are evaluated on the same pre-treatment quantities).
- It is therefore not a post-treatment variable of the event it describes. For the local estimand, conditioning on it does not create the classic post-treatment selection bias.
- **However, interference applies** (§6): earlier treatments in the same search change the states of later events.
- The bench shows exactly this. Rescue rates were 7.14% treated against 7.35% withheld: a −0.21 percentage-point imbalance, about 2 SE on 49 positions.
- I therefore accept the remedy. Results are reported both **unconditionally, over all eligible events** (intention-to-treat: P(searched and cut | eligible)) and conditionally on rescue, with the rescue-rate balance shown as a diagnostic.

## §5 — DEFER-G2I

**Position: agree. The review's prompt led me to two real gaps.**

**Definition (adopted).** G2I is *an ordering intervention that explicitly controls the ordinal-dependent heuristics; it is not guaranteed to leave all other search behaviour unchanged.* Alpha updates, cutoff timing, history and TT contents change by design, because those *are* the effects of ordering.

**Gap 1 — move-count pruning excess (found while answering §5).**
- Natively, the move at ordinal = LMP threshold triggers `skip_quiet_moves()`, so no quiet with a higher ordinal is ever emitted.
- Under G2I, a pending deferred capture can hold that native ordinal while quiets with *higher* native ordinals are emitted first. One of them triggers the skip on its own check, but it has already been emitted, so it is searched (unless Step 15 prunes it).
- G2I can therefore search quiets that native search would never have generated.
- This is inherent to deferral; exact emulation would need cross-move look-ahead.
- **Added:** `lmp_excess` counts quiets emitted while a pending deferred capture holds a native ordinal at or above the LMP threshold, under Step 15's entry conditions.

**Gap 2 — silent ordinal fallback.**
- If a deferred capture is emitted when the ordinal FIFO is empty, the current code falls back to the actual moveCount without recording it.
- That is exactly the "artificial ordinal" the review warns against.
- **Fixed:** this now counts as `fifo_fallback`. A non-zero count fails G1 for G2I.

**Verification coverage.**

| Requested case | How it is covered |
|---|---|
| Multiple deferred captures | `multi_defer_nodes` counter, plus the per-node ordinal permutation check (no duplicate or out-of-range ordinals; `ord_errors` must be 0) |
| Illegal candidates interleaved | By construction: native ordinals are assigned in the search's legal-move count, not the picker's emission count. A targeted unit position is added. |
| TT move | Never deferred: `select()` skips the TT move before the deferral test. Asserted in DIAG. |
| Quiet skip while a capture is pending | `lmp_excess` (gap 1) |
| Cutoff before deferred captures are emitted | `deferred − deferred_emitted` at node exit (already recorded) |
| Candidates generated or suppressed differently | `lmp_excess` is the identified case. Any other is reported as a limitation, not assumed absent. |
| All consumers of moveCount | S000:1137, 1157, 1169, 1323, 1362, 1545 (enumerated by grep). The rest are root-only or zero checks. Listed in RD-002 §4.3. |

The existing build gates already prove three identities on the bench:
- PARENT ≡ frozen DEFER
- ADMIT(p=0) ≡ S000 (detect-only is side-effect-free)
- OFF ≡ S000 (bookkeeping is neutral without deferral)

## §6 — Amendment A4: interference

**Position: agree. My statement that interference biases local estimates toward zero was an unjustified assumption, and I withdraw it.** Earlier interventions change TT contents, histories, bounds, eligibility and remaining budget. Those changes can attenuate, amplify or reverse a measured difference.

**Estimand (renamed).** "Local treatment effect under the mixed-admission policy with probability p." It is not a contrast against an untreated native search. Clustering by root handles statistical dependence, not causal interference; I agree with that distinction.

**Policy-level dose-response (adopted).**
- Whole searches on identical roots, budgets and initial state, with ADMIT at p ∈ {0, ¼, ½, ¾, 1}.
- p = 0 ≡ native (or ≡ parent for G3X) and p = 1 ≡ COMP; both are already build gates.

**Endpoints at the policy level:**
- root-move divergence from p = 0
- depth reached and node efficiency
- the local counters

**Interference diagnostic.** If the per-event local effect changes systematically with p, interference is present and the local estimate is policy-specific. This comes almost free, because every p-run also yields local estimates.

**Caution.** Decision-quality dose-response at the policy level needs either games or a strong independent referee. CIA-001's 5M referee agreed with itself on only 75 of 124 positions. The decision-quality version therefore belongs in G4: an optional p = ½ game arm, which the owner may approve.

**Repeated visits.** Agreed. The treatment unit is defined as the triple (position key, move, ply). Repeated visits within a search share an assignment by design and are counted per visit; inference is clustered at the root.

**Cost:** three more p-values × 4 models on D2-test. Included in the revised budget (§9).

## §7 — Amendment A5: placebo matching

**Position: agree, with one design decision stated openly.**

**Stratified rates (adopted).** Placebo selection rates are calibrated per stratum on D2-cal, frozen as a table and loaded at start, with the table's hash recorded in the report.

| Stratification variable | Bins |
|---|---|
| Requested depth | 4–5, 6–8, 9–12, ≥ 13 |
| Native reduction R | 1, 2, 3, ≥ 4 |
| Ordinal | 2–3, 4–7, ≥ 8 |
| Node type | cut / all (non-PV only) |

That gives 96 cells, with empty cells merged hierarchically: ordinal first, then R. A coarse phase bin (non-pawn-material tercile) is added for DISSENT and G3X only, where events are plentiful (55K–290K per 51 bench positions). DEFER and ANCHOR events are too sparse for that many cells, so their stratification is reduced to depth × node type.

**Magnitude matching.**
- G3P and G2P: fixed at +1 ply.
- G3X: placebo relief calibrated to the predicate events' mean relief. The bench mean was 819 units; D2-cal sets the frozen value.
- G2I: one deferral per selected capture.

**Design caution: matching on R partly matches the signal.**
- Native R contains `statScore`, which includes main history. DISSENT's predicate requires `statScore ≤ 0`, so its events have systematically large R.
- An R-matched placebo therefore selects heavily reduced moves that are partly "main-history-unfavourable", but with random *contextual* history.
- I adopt this deliberately: it makes G3 a sharper test. The question becomes "does *contextual agreement* add information beyond 'this move is heavily reduced'?", rather than "does the predicate beat random moves?".
- The unstratified placebo is kept as a secondary comparison, so both questions are answered.
- The placebo never conditions on the contextual history values themselves.

**Reporting.** Achieved matching on D2-test is reported cell by cell (predicate against placebo event distributions). Rates are not adjusted afterwards.

**ADMIT and PLACEBO interaction (clarified).**
- PLACEBO uses two independent coins with different seeds:
  1. Selection: `SEED_PLACEBO`, at the cell's rate, among guard events.
  2. Admission: `SEED_ADMIT`, at p, among selected events.
- ADMIT uses only the admission coin, among predicate events.
- The header tests confirm the coins are independent: joint frequency 0.24935 against 0.25 expected.

## §8 — Amendment A6: failure taxonomy

**Position: agree.** "Archive the mechanism" overstated what a proxy gate can show.

**Outcome classes (adopted).**

| Failure | Gate | Meaning |
|---|---|---|
| Mechanical | G0, G1 | The implementation does not do what it says. Strict; fix or archive the build. |
| Mechanistic | G2, G3 | The local explanation is unsupported |
| Computational | B2-type efficiency tests | No gain on the stated efficiency metric |
| Competitive | G4, G5 | No strength gain under the tested conditions |

A G2 or G3 failure is recorded as *failure to support the stated mechanism*. By default it ends investment, but it is not represented as proof that the engine cannot gain strength.

**DEFER specifically.** DEFER's stated hypothesis *is* prioritisation: "modifies when information is discovered rather than requiring more information" (handover). Nodes-to-depth is therefore close to the claim itself, so failing it is a computational failure. I agree it does not decide competitive value.

**Exception pathway E (defined now, before any data).**
- At most **one** model that passes G0–G1 but fails G2/G3, or the computational test, may enter G4, with the owner's explicit approval.
- It counts as one of the **three** G4 hypotheses in the Bonferroni family (α = 0.0167 each), with the same 40,000-game cap.
- It is reported as an exception, with its failed gate stated.

## §9 — Amendment A7: statistics and measurement

**Position: agree. The power analysis changes the design.**

**Planning estimates.** These come from per-position counters in the 51-position bench ADMIT runs at p = ½ (development data). Settings: cluster bootstrap, two-sided α = 0.0125 (Bonferroni over 4 models), 80% power, 100K nodes.

| Model / endpoint | Control rate | Position-level SD | MDE with 300 positions | MDE relative to control |
|---|---|---|---|---|
| ANCHOR P(cut) | 12.45% | 4.9 pp | 0.99 pp | 7.9% |
| ANCHOR nodes per event | 12.4 | 5.8 | 1.43 | 11.6% |
| DEFER nodes per eligible node | 18.2 | 19.9 | 8.8 | **48.5%** (only 11 of 51 positions had any eligible node) |
| DEFER P(node cut) | 59.0% | 26.7 pp | 13.4 pp | 22.6% |

**Consequences (adopted).**
1. **Positions, not events, set the power, so positions are increased.**
   - D2 grows from 500 to **1,200**: D2-cal 300 and D2-test 900.
   - **100K nodes is the primary inference budget** for G2 and G3, on all 900 test positions.
   - 1M nodes runs on a frozen random 300 of the test positions, as a consistency check on direction and magnitude, not as a significance gate.
   - With 900 positions, ANCHOR's P(cut) MDE falls to about 4.6% relative.
2. **DEFER gets its own cohort, D2-DEFER.**
   - 3,000 additional positions, screened by a DIAG detection pass at 100K for the *presence* of an eligible node. Screening is on eligibility, never on outcome.
   - Screened-in positions form D2-DEFER-test; the screen's own runs are discarded.
   - Expected MDE for nodes per eligible node is about 15% relative. DEFER's bench effect was +51% (direction: more nodes), so this is adequate to detect an effect of that size.
3. **Ancestry.**
   - The 600 in-game positions are capped at 2 per source game and clustered by source game.
   - UHO roots are separate clusters.
   - Bootstraps resample clusters.

**Primary endpoints (frozen).**

| Model | Primary local endpoint (G2) | Denominator | Minimum meaningful effect |
|---|---|---|---|
| DISSENT-G3P | ΔP(cut) among predicate events | applied / withheld events | ≥ 5% relative to control |
| DISSENT-G3X | ΔP(searched ∧ cut) among pruning-eligible events (unconditional, ITT); conditional rescue productivity is secondary | eligible events | ≥ 5% relative |
| DEFER-G2I | Δ nodes until the node resolves, among nodes with ≥ 1 eligible capture; P(node cut) must not fall | eligible nodes | ≥ 10% relative |
| ANCHOR-G2P | ΔP(cut) among the first qualified alternative after a TT fail-low | applied / withheld events | ≥ 5% relative |

**Rules for all endpoints:**
- The estimator is the pooled ratio difference. The position-weighted estimator is reported as a sensitivity check.
- Confidence intervals are 98.75% cluster-bootstrap intervals (Bonferroni over 4 models).
- **G2 passes only if the lower bound excludes 0 in the predicted direction *and* the point estimate reaches the minimum meaningful effect, at 100K.** The 1M subset must agree in sign.
- Positions with no eligible events add nothing to event ratios; their number is reported.
- Fixed-node searches always run to completion. An engine error is a run failure, never an exclusion.
- Repeated visits count per visit.

**"Best" includes tie-break promotions.**
- At non-PV nodes S000 promotes an equal-valued move with probability tied to `nodes & 14` (S000:1511), so "became best" carries node-count noise.
- That is why ΔP(best) is secondary.
- At null-window nodes "raise" equals "cut", so "raise" is dropped as a separate endpoint.

**Sampled event trace (adopted).**
- A deterministic coin with `SEED_TRACE` (default rate 1/64), capped at 200 lines per search.
- Fields: model, ply, depth, R, dNative, d, ordinal, cut/all node, statScore, main and contextual history sums (raw), stratum, treatment, delivered dose, re-search, outcome, nodes.
- Emitted only in DIAG, ADMIT and PLACEBO builds.
- Purposes: placebo matching diagnostics, dose reconstruction, eligibility transitions and ANCHOR's predictability features.

**Revised Step B + C budget.** About 18 billion nodes:
- 8 DIAG builds × (D2-cal + D2-test) ≈ 5.8 billion
- about 31 policy/twin runs on D2-test (900 × 100K + 300 × 1M) ≈ 12 billion
- the DEFER screen and cohort ≈ 0.5 billion

That is **about 15 CPU-hours, or roughly 1.3–1.5 hours of wall time** at 12 workers, using CIA-001's measured 3.8M nodes/s aggregate. It is about 50% above the "under 10 CPU-hours" the owner approved. **I am flagging it for confirmation rather than assuming the increase is covered.**

## §10 — Independent review

**Position: agree.** RD-001 shows what an outside challenge is worth, and my own assumptions failed twice in this revision: the interference direction and the G2I ordinal fallback.

I will submit for non-binding review at five points:
1. Before freezing build v2 and this revision's endpoints
2. After the G1 dose results
3. Before interpreting G2/G3 causally
4. Before any G4 request
5. Before any claim of superiority

The owner chooses the reviewers.

## §11 — CONF-A

**Position: agree.**
- CONF-A tests the frozen G1; RD-002 tests mechanism and enhancement. Neither depends on the other.
- The frozen binaries stay untouched, verified by SHA-256 before and after each session.
- Fixed-node CONF-A may share the machine with Step B/C audits, since both are deterministic.
- Any equal-time run (G5) gets the machine to itself.

---

## Implementation list for build v2 (not yet done)

1. **Header.** New counters:
   - `unclassified`
   - `research_t` / `research_w`
   - `ext_mismatch`
   - `lmp_excess`
   - `fifo_fallback`
   - `multi_defer_nodes`

   Also: the stratified placebo-rate table loader (with hash), the sampled trace, and a `SEED_TRACE` coin.
2. **Patches.**
   - G3X: `LOBE_RD2_NO_LMR` (P10), the extension-mismatch counter, node-level spend.
   - G2I: `LOBE_RD2_ADMIT_ISO`, the LMP-excess and FIFO-fallback counters, a multi-deferral counter.
   - G3P/G2P: re-search counters.
   - All models: trace hooks.
3. **Builder.** 31 builds; the parity matrix above; G1 conditions (`fifo_fallback == 0`, `ord_errors == 0`, dose assertions).
4. **Tests.** Header tests for the rate table and trace sampling. A targeted G2I unit position set covering the §5 cases.
5. **D2.** 1,200 positions plus 3,000 DEFER screening positions, with the ancestry cap and frozen seeds.

**Limitations that remain:**
- No root-PV lineage for internal events.
- G2I's `lmp_excess` divergence is measured, not removed.
- Local effects are policy-specific under interference.
- Stratification is coarse for sparse mechanisms.
- The bench-based power figures are planning estimates from 51 positions.

---

## Addendum R1.1 (2026-12-04) — second-round concerns

Still no D2 evidence collected. Accepted changes are recorded as Amendments A11–A16 in `RD-002-enhancement-plan.md` §11.

**A correction to the reviewer's dose figure (the table was right; the chart labels were shuffled).**

| Parent | Dose 0 | Dose +1 | Dose +2 | Non-+1 total |
|---|---|---|---|---|
| DISSENT-G1 | 1.8% | 92.7% | 5.5% | 7.3% |
| ANCHOR | 15.7% | 81.6% | 2.7% | 18.4% |

These are bench classifications only. D2 is authoritative.

### 1. Placebo magnitude: match the distribution, not the mean — **agree (A11)**

- **G3X.** The placebo relief is now drawn from the empirical distribution of predicate reliefs on D2-cal, as a frozen 16-quantile table. Each event's quantile is picked by a third coin, `SEED_RELIEF`. The mean alone would give the placebo a different spread of integer crossings, and the crossing *is* the effective treatment.
- **G3P and G2P.** The dose is a fixed ply. The *delivered* dose distribution is reported for predicate and placebo events side by side, using the same post-hindsight classification.
- **G3X effective treatment.** The analogue is whether the pruning-depth estimate actually changed. New counters: `prune_depth_changed_t` / `_w`.

### 2. Policy-level variation does not uniquely establish interference — **agree, with a sharper statement (A12)**

- If the local effect changes systematically across p, beyond sampling noise, the outcome or the eligible-event composition depends on other events' assignments: a SUTVA violation.
- It does **not** say which mechanism is responsible: TT or history outcome interference, or a compositional shift in which events become eligible.
- Constant effects across p do not prove there is no interference, since effects can cancel.
- The diagnostic is renamed: "dependence on others' assignments: one-directional test".
- The stratum composition of eligible events is reported at each p, which separates composition shifts from outcome shifts as far as the strata allow.
- **Design property.** The admission coin is compared with a threshold, so the treated sets are *nested* across p: treated at ¼ ⊂ treated at ½ ⊂ treated at ¾. The dose-response is therefore monotonically coupled event by event, which makes it sharper than independent draws would.

### 3. DEFER's detectable effect (≈ 15%) exceeds its minimum meaningful effect (10%) — **agree; that was an inconsistency in my design (A13)**

- Raising the minimum meaningful effect to fit the available power would move the goalposts, so the sample size changes instead.
- MDE ∝ 1/√(contributing positions). Reaching ≤ 10% needs about 2.25× the expected 650 contributing positions.
- **D2-DEFER becomes eligibility-screened until 1,500 contributing positions are reached.**
  - Screening follows a frozen order from a frozen candidate list, and stops on the eligible count, never on any outcome.
  - Expected about 7,000 positions screened. Extra cost about 1.6 billion nodes, roughly 1.3 CPU-hours.
- **General rule (for every model).**
  - The D2-test sample size is fixed *after* estimating position-level variance on D2-cal, so that MDE ≤ MME at 80% power.
  - D2-cal effect estimates feed no gate. Only the nuisance variance is used, so this is sample-size re-estimation on a separate split, not peeking.
- **Warning for G3X.** Its ITT endpoint may be underpowered at any feasible sample. On the bench, rescued moves cut off only 48 times in 10,304 rescues (0.47%), so the ITT effect is roughly 7% × 0.47%. If D2-cal confirms that, G3X will be reported as *underpowered at the stated MME*, not as having passed or failed.

### 4. Computational return — **agree as a mandatory report; not a gate, as the reviewer proposed (A14)**

Reported for every model, both arms, with 98.75% cluster CIs:
- **Move-level.** Return R = (cut_t / nodes_t) ÷ (cut_w / nodes_w), plus nodes per cutoff.
- **Node-level.** Spend at nodes with exactly one eligible event, where attribution is unambiguous. Moves charge their own subtree, but an earlier cutoff also saves sibling work, so the node is the better accounting unit.
- **Policy-level.** At fixed root nodes, depth reached and root-move divergence across p. Total spend is fixed there, so the return shows up as displacement.

The decisive "decisions per unit of computation" measure stays where the reviewer puts it: games at equal nodes, then equal time.

### 5. Keep related positions together across the cal/test split — **agree (A15)**

- The split is made by cluster, not by position.
- Game positions cluster by source game *and* by that game's tournament opening root, so two games from the same opening pair fall in the same split.
- UHO roots carry no move history, so relatedness cannot be reconstructed for them. They are treated as independent clusters, and this is listed as a limitation.
- No D2 UHO root may coincide with a source-game opening root (exclusion list).

### 6. Interrupted internal searches — **agree; this was a real bias in my code (A16)**

- Treatment counters increment at the decision, but outcomes are recorded only after the stop check. An event in flight when the root budget expires therefore enters the denominator with no outcome.
- Treated events have bigger subtrees, so they are more likely to be the ones in flight. The bias is small (at most one in-flight event per ply of the stopping path) but asymmetric.
- **Fix:** new counters `done_t` / `done_w` (events whose search completed). **Completed events are the only denominators.** `aborted = applied − done` is reported.
- The same applies to G3X rescues.
- DEFER's node-level outcomes were already completion-only: aborted nodes never reach Step 23.

### Further additions

- **DEFER extra candidates.** `lmp_excess` quiets also get outcome counters (`lmp_excess_cut`, `lmp_excess_best`). This answers the reviewer's question about whether the extra candidates matter.
- **G3X ITT outcomes.** v2 tracks outcomes for *all* eligible events in both arms, not only rescues, so the unconditional endpoint can actually be computed.
- **ANCHOR's variable dose.** The reviewer's open hypothesis, that ANCHOR's original variable dose may itself help, is exactly the COMP-against-PARENT policy comparison (Q2). It is now listed as an explicit secondary question.

**Revised compute for Steps B and C:** about 17 CPU-hours (about 19.6 billion nodes), up from about 15 because of the larger DEFER cohort. **It still needs the owner's explicit confirmation.** A reviewer's recommendation is not an owner approval.
