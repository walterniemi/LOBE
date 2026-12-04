# RD-001 — Independent Research Director assessment of the Stockfish2LOBE engine series

**Date:** 2026-12-03
**Status:** Discovery review. Makes no strength claims and runs no new tournaments.
**Scope:** RAE, SCP, NEXUS Gen1/Gen2, CMRA and FINAL quartets; CIA-001; the frozen confirmation set; the historical lineage of each mechanism.
**Reproduction:**
- Scripts: `Stockfish2LOBE/experiments/RD-001/` (`ledger.py`, `probe.py`).
- Outputs: `LOBE-Arena/rd001-offline/` and `LOBE-Arena/rd001-tests/`. Commands are in the appendix.

All files are uncommitted working-tree additions. No existing file was edited.

---

## 1. Verdict

1. **No engine in the series has shown an effect, positive or negative.**
   - The 19 distinct engine-versus-S000 comparisons are statistically indistinguishable from all being zero: Σz² = 16.95 on 19 df, p = 0.59.
   - The largest result, DISSENT Gen2 at +34.9 Elo (z = 1.60), sits below the +37 Elo expected for the best of 19 comparisons when every true effect is zero.
2. **This is not evidence that the mechanisms are useless.**
   - An 80-game screen can only detect effects of about 55 Elo or more.
   - Single search changes to a mature Stockfish are, realistically, worth a few Elo at most.
   - **The program's binding constraint is measurement design, not ideas or compute.** At 100K nodes, a properly powered sequential test costs hours, not weeks.
3. **Several mechanisms are duplicates of each other or of earlier LOBE work.**
   - About eight arms test one hypothesis: weight continuation history more heavily than native Stockfish does.
   - DISSENT continues the QFLOW-1 / QREL-FLOW line. QREL-FLOW went from +43.7 Elo in discovery to −21.1 in confirmation.
   - REBOUND re-implements S019's R1 GAP re-search, which lost to a random control.
   - ANCHOR generalises E018-A, which changed 0 of 48 holdout decisions.
4. **Recommendation.**
   - Stop running 80-game discovery quartets.
   - Fund measurement infrastructure: sequential testing, placebo arms, intervention counters and an independent referee.
   - Run at most three preregistered sequential tests, DISSENT Gen1 first, each with a placebo control.

Deprioritised:

| Mechanism | Reason |
|---|---|
| CREDIT | Promising-looking statistics conceal an unsupported premise |
| REBOUND | Its admission design guarantees cheap, low-information verifications |
| MultiPV / probe architectures | Measurable overhead, no benefit |
| Combinations (TRINITY-style) | Premature until a single arm is confirmed |

What the handover gets right, and this review relies on:
- Treat negative results as evidence.
- Separate activation from productivity from causation.
- Consensus among related engines is not ground truth.
- Fixed-node results do not establish equal-time results.

The disagreement is about how much the existing tournament evidence can carry. My answer is: almost nothing.

---

## 2. Corrections and updates to the handover

| Handover statement | Finding | Source |
|---|---|---|
| Five tournaments, 1,600 games | A sixth, **FINAL-QUARTET, completed 320 games**: TRINITY −8.69, GRADIENT −4.34, SENTINEL +8.69, PRISM +8.69. | `cmra-quartet-build-v1/final-quartet-100k-v1/summary.json` |
| CIA-001 is a proposal | **CIA-001 is implemented and has run on the 124-position cohort. It is null.** No CMRA arm is distinguishable from S000: 1M search with a 5M referee gives deltas from −1.32 to +1.08 cp, and every CI spans 0. | `experiments/CIA-001/RESULTS.md` |
| Six engines for the championship | The actual frozen set is S000, DISSENT-G1/G2, CONTEXT-G2, ANCHOR, DEFER, **SENTINEL, PRISM**. RESERVE-G1 is not frozen. | `experiments/CIA-001/confirmation-freeze.json` |
| SCP: −17.39 / −17.39 / −17.39 / −26.11 Elo against Stockfish | SCP played **20 pairs (40 games) per engine** against the control, not 80. CONVERGE, EXPLORE and PRESERVE played move-for-move **identical games**, so they are one measurement. All four numbers measure the cost of the MultiPV-2 probe harness, not the mechanisms. | `scp-quartet-100k-v2/manifest.json`; RD-001 ledger |
| MCV and FUSION "0.00 Elo" | These are not estimates. All 40 of 40 pairs were move-identical to the control, so these engines played exactly like it. | RD-001 mirrored-pair check |
| DISSENT positive on two cohorts; pooled p ≈ 0.0486 | The cohorts are indeed disjoint, and the p reproduces exactly (0.048640, sign-flip). However: the two engines are nested treatments (Gen2 fires on a subset of Gen1's nodes); the pooling was chosen after seeing both results; and with Bonferroni correction p = 0.19 over 4 comparisons and 0.92 over 19. | §4.4 |
| ANCHOR cutoff yield 12.23% | The counter cannot be causal. Native Stockfish already re-searches every reduced fail-high at full depth (S000 `search.cpp:1375-1387`). | §6.3 |
| REBOUND's small verification cost (~6 nodes) suggests informational redundancy | It is an artefact of admission. Each verification's original subtree must be at most half the remaining allowance (`prior <= (total/50 - charged)/2`), and the 2% allowance is per `go`, first come first served. REBOUND therefore selects cheap near-frontier nodes by construction. | `LOBE-15-REBOUND/engine.patch`, `lobe_cmra.h` |
| ANCHOR favoured-side conversion | Algebraically vacuous. In colour-reversed pairs against one opponent, favoured-side advantage = disadvantaged-side advantage = 2(s − ½) for every engine. The handover rightly hesitates; it is an identity, not a coincidence. | arithmetic |
| "Distinct search trajectories" as activation evidence | Any active patch changes 11–19% of 100K root moves (§9), so divergence shows a patch is live, not that it is useful. A ±1% node-budget change alters only 0.8%, so divergence is not stopping-point noise. | RD-001 B3 |
| Historical families should be inspected | They contain direct precedents: DISSENT ≈ QFLOW-1 / QREL-FLOW / FLOW-COMMITTEE / FLOW-EQUILIBRIUM; REBOUND ≈ S019 R1 GAP; ANCHOR ≈ E018-A. | §5.3 |
| 1,000 games powered for +17 Elo | The arithmetic is right for +17, but +17 is not a plausible true effect after selection. Under a sceptical prior, the observed estimates shrink to 1–6 Elo. | §4.3, §4.6 |
| — | **SPRT has never been run in LOBE**, although both experiment protocols call for it. fastchess v1.8.3, which supports pentanomial SPRT, is installed and was used by the earlier runners. | `Stockfish2LOBE/EXPERIMENT_PROTOCOL.md`; history review |
| — | **FINAL-QUARTET audit builds cannot compile.** `LOBE_AUDIT(++x)` expands to `finalAudit.++x`, and TRINITY defines its audit struct twice. FINAL arms therefore have no counters. Competitive builds are unaffected. | `research/final-quartet` patches |
| — | The **cohort sampler's exclusion list is stale.** It only reads `LOBE-Arena/*/plan.json`, but later plans now live under `LOBE/`. Re-running seed 20261203 would regenerate the NEXUS Gen1 cohort. RD-001 provides an explicit list of 2,029 roots to exclude. | §8.3 |

---

## 3. Evidence ledger

`ledger.py` rebuilds every row from the per-game PGN headers and asserts exact equality with the stored W/D/L, pentanomial, score and Elo. All 24 rows pass. It also derives the "inert" and "shared" labels from the games themselves rather than taking them on trust: inert arms are the ones whose two games in every pair are move-identical. Stored bootstrap CIs agree with an independent pair bootstrap to within one pair-score quantum (see §10, deviation 1).

- **SE** is the pentanomial standard error over complete colour-reversed pairs.
- **p** is the exact two-sided sign-flip test on pair scores.
- Full identities (exe and patch SHA-256, experiment commit, control exe, build-manifest SHA-256) are in `rd001-offline/ledger.json`.

| Tournament | Arm | Status | W-D-L | Pentanomial | Elo | SE | z | p |
|---|---|---|---|---|---|---|---|---|
| RAE | REDUCE | active | 21-38-21 | [0,5,30,5,0] | 0.00 | 13.9 | 0.00 | 1.000 |
| RAE | DEFER | active | 25-34-21 | [0,9,20,9,2] | +17.39 | 22.3 | +0.78 | 0.561 |
| RAE | END | active | 20-36-24 | [0,10,24,6,0] | −17.39 | 17.4 | −1.00 | 0.454 |
| RAE | MCV | **inert** (40/40 mirrored) | 22-36-22 | [0,0,40,0,0] | 0.00 | 0 | — | 1.000 |
| SCP | CONVERGE / EXPLORE / PRESERVE | **one shared harness measurement** | 9-20-11 | [0,6,10,4,0] | −17.39 | 28.0 | −0.62 | 0.754 |
| SCP | PRESSURE | harness measurement | 5-27-8 | [0,7,9,4,0] | −26.11 | 29.1 | −0.90 | 0.549 |
| NEXUS-G1 | RESERVE | active | 22-39-19 | [0,8,21,11,0] | +13.03 | 19.1 | +0.68 | 0.648 |
| NEXUS-G1 | CONTEXT | active | 15-44-21 | [0,12,22,6,0] | −26.11 | 18.3 | −1.43 | 0.238 |
| NEXUS-G1 | DISSENT | active | 23-40-17 | [0,6,22,12,0] | +26.11 | 18.3 | +1.43 | 0.238 |
| NEXUS-G1 | FUSION | **inert** (by design) | 22-36-22 | [0,0,40,0,0] | 0.00 | 0 | — | 1.000 |
| NEXUS-G2 | RESERVE | active | 16-43-21 | [0,13,19,8,0] | −21.74 | 19.9 | −1.09 | 0.383 |
| NEXUS-G2 | CONTEXT | active | 19-44-17 | [0,9,21,9,1] | +8.69 | 20.6 | +0.42 | 0.833 |
| NEXUS-G2 | DISSENT | active | 25-38-17 | [0,8,17,14,1] | +34.86 | 21.9 | +1.60 | 0.169 |
| NEXUS-G2 | FUSION | **inert** (by design) | 21-38-21 | [0,0,40,0,0] | 0.00 | 0 | — | 1.000 |
| CMRA | CREDIT | active | 13-48-19 | [0,13,20,7,0] | −26.11 | 19.3 | −1.36 | 0.263 |
| CMRA | MIRROR | active | 13-51-16 | [0,12,19,9,0] | −13.03 | 20.1 | −0.65 | 0.664 |
| CMRA | REBOUND | active | 16-41-23 | [0,16,15,9,0] | −30.48 | 21.6 | −1.42 | 0.230 |
| CMRA | ANCHOR | active | 24-36-20 | [0,10,16,14,0] | +17.39 | 21.4 | +0.81 | 0.541 |
| FINAL | TRINITY | active | 15-48-17 | [0,10,22,8,0] | −8.69 | 18.6 | −0.47 | 0.815 |
| FINAL | GRADIENT | active | 17-45-18 | [0,10,21,9,0] | −4.34 | 19.2 | −0.23 | 1.000 |
| FINAL | SENTINEL | active | 17-48-15 | [0,9,20,11,0] | +8.69 | 19.6 | +0.44 | 0.824 |
| FINAL | PRISM | active | 16-50-14 | [0,7,24,9,0] | +8.69 | 17.5 | +0.50 | 0.804 |

**Engine identity.** Engine numbers collide across branches; for example, 13–16 name both the CMRA and the FINAL arms. Use `<NAME>-<GEN>-<patch sha8>` instead:

| ID | Executable SHA-256 | Experiment commit |
|---|---|---|
| DISSENT-G1-8c1a28c5 | `228bc8e6df2f05c3…` | `4cd06a77` |
| DISSENT-G2-4385c369 | `aea730648456675f…` | `d3cf05ef` |
| DEFER-bce8d827 | `39b0260b8788500c…` | `aaa73792` |
| ANCHOR-68f699a3 | `aa4c87f4f1aea211…` | `a475d335` |

The executable and NNUE SHA-256 of every frozen candidate were re-verified against `confirmation-freeze.json` before the RD-001 probes.

---

## 4. Statistical validity

### 4.1 The noise floor

With UHO openings almost every pair splits; the both-lost pentanomial bin is empty in every row. Pairing therefore roughly halves the error compared with a game-level estimate.

Even so, a 40-pair arm has an SE of about 18–22 Elo, so its 95% CI is about ±40 Elo. The historical same-engine control E001 (two byte-identical SF19 binaries, sha256 `5fac9976…`, 40 games at 10+0.1) scored 21.5/40, which is +26 Elo for one copy against the other.

### 4.2 The whole series looks like all-null

Of the 24 comparisons, 3 are inert and the SCP trio counts once, leaving **19 distinct comparisons**. Source: `rd001-offline/ledger.json`, key `dispersion`.

| Quantity | Observed | Expected if every true effect is 0 |
|---|---|---|
| Mean | −3.0 Elo | 0 |
| SD of estimates | 19.8 Elo | ≈ mean SE = 20.3 Elo |
| Σz² | 16.95 (df 19) | 19 (p = 0.59) |
| Largest \|z\| | 1.60 (DISSENT-G2) | expected max 1.84, i.e. ≈ +37 Elo |
| P(at least one null \|z\| ≥ 1.60) | — | 0.89 |
| Signs | 8 positive, 10 negative, 1 zero | symmetric |

There is no excess dispersion, which is what real effects of tens of Elo would produce. Nothing in the series needs an explanation beyond sampling noise.

### 4.3 Winner's curse

Selecting the best of about 20 noisy estimates guarantees that its true value is far smaller than its observed value. The calculation below is a normal-normal shrinkage of each estimate toward 0 under a prior SD τ on true effects.

**Why τ = 2–5 Elo is the realistic prior.** This is background knowledge of Stockfish development, not LOBE evidence:
- Accepted search patches to modern Stockfish are typically worth low single-digit Elo, and are confirmed by SPRT over tens of thousands of games.
- The baseline's own source says the LMR-adjacent parameters "have proven non-linear scaling … optimized to time controls of 180 + 1.8 and longer" (S000 `search.cpp:76-83`).

| Arm | Observed | τ = 2 | τ = 5 | τ = 10 |
|---|---|---|---|---|
| DISSENT-G2 | +34.9 | +0.3 | +1.7 | +6.0 |
| DISSENT-G1 | +26.1 | +0.3 | +1.8 | +6.0 |
| ANCHOR | +17.4 | +0.2 | +0.9 | +3.1 |
| DEFER | +17.4 | +0.1 | +0.8 | +2.9 |
| SENTINEL / PRISM | +8.7 | +0.1 | +0.5 / +0.7 | +1.8 / +2.1 |

### 4.4 The pooled DISSENT claim

- **Pooled data:** Gen1 + Gen2 = 80 pairs, 48-78-34, s = 0.54375, +30.5 Elo, SE 14.2, z = 2.16.
- **The exact sign-flip p is 0.048640**, which reproduces the handover.

Three problems:
1. **Nested treatments.** Gen2's predicate is identical to Gen1's, but Gen2 restores the ply only when its 512–1024-unit relief crosses an integer reduction boundary. That is a subset of Gen1's firings, and it is identical to Gen1 when the recent-history sum is at least 6144. The two are not independent replications of a mechanism; they are one mechanism at two doses.
2. **Post-hoc pooling.** Gen2 was designed from Gen1's result, and the pool was formed after both were observed.
3. **Multiplicity.** Bonferroni correction gives p = 0.19 over the 4 NEXUS-G2 arms, 0.92 over 19 comparisons, and 1.0 over 24.

### 4.5 Family-level evidence (post hoc)

The pools below are inverse-variance pools. They assume independence, but arms within a tournament share openings.

| Family | Members | Pooled Elo | p | Heterogeneity (Q, df, p) |
|---|---|---|---|---|
| Contextual history ("trust continuation history more") | DISSENT-G1/G2, GRADIENT, MIRROR, CONTEXT-G1/G2, PRISM, SENTINEL | +4.6 ± 6.8 | 0.50 | 7.2, 7, 0.41 |
| Depth relief / extra investment | DISSENT-G1/G2, GRADIENT, ANCHOR, END, RESERVE-G1/G2, SENTINEL, REBOUND | +2.5 ± 6.6 | 0.71 | 10.0, 8, 0.27 |
| Depth suppression | REDUCE, MIRROR | −4.2 ± 11.4 | 0.71 | — |
| Routine-exchange (RAE) | REDUCE, DEFER, END | −2.1 ± 9.8 | 0.83 | — |

**Historical lineage at 10+0.1.** These results come from branch summaries and were not re-derived by `ledger.py`:
- QFLOW-1: 9/19/12.
- QREL-FLOW: discovery 13/19/8, then confirmation 19/24/23 (gate failed).
- FLOW-COMMITTEE: 7/27/6.
- FLOW-EQUILIBRIUM: 8/24/8.
- **Combined: 226 games, 56W/113D/57L, 49.8%.**
- Sources: `research/arena-results/quantum-four-study-v1/summary.json`, `LOBE-Arena/qrel-flow-confirmation-v1/summary.json`, the Gen IV/V branch summaries.

The contextual-history idea has now been screened about a dozen times in two eras. Its pooled estimate is within a few Elo of zero.

### 4.6 Power

- **Per-pair SD.** σ_pair ≈ 128 Elo; that is, a 40-pair SE of about 20 Elo times √40.
- **Minimum detectable effect** (80% power, two-sided α = 0.05) = 2.8σ/√n:

| Pairs | Games | Minimum detectable effect |
|---|---|---|
| 40 | 80 | ≈ 57 Elo (the discovery quartets) |
| 500 | 1,000 | ≈ 16 Elo (handover plan); **≈ 20 Elo** after Bonferroni over 6 engines |
| ≈ 5,100 | ≈ 10,300 | 5 Elo |
| ≈ 32,000 | ≈ 64,000 | 2 Elo |

**Expected outcome of the handover's 6 × 1,000 fixed-sample championship:** under realistic effects, all six arms come out inconclusive. Without adjustment, about 0.3 false positives are expected. The plan would cost about 25 CPU-hours and would not answer the question. §8 replaces it with sequential tests that stop early when the evidence is clear.

### 4.7 Design problems that limit interpretation

- **Different cohorts in every tournament** (SCP is a 20-root subset of RAE's). Engines from different tournaments cannot be ranked against each other; the §6 table in the handover is descriptive only, as it says.
- **Two runners with different rules.** RAE and NEXUS used fastchess with a 150-move cap. SCP, CMRA and FINAL used python-chess with automatic draw claims; CMRA and FINAL score a 300-ply cap as a draw, while SCP censors it. Cap draws changed no conclusion.
- **Fixed 100K nodes** gives about depth 15–16 from the diagnostic positions (§9). That is far below the ≥ 180+1.8 regime where Stockfish's LMR is tuned. Every LMR-adjacent result here may be budget-specific, and the baseline's own comments warn about exactly this.
- **No counters for NEXUS, RAE or FINAL arms.** DISSENT's firing rate has never been measured.

### 4.8 What is sound

These parts of the infrastructure are trustworthy and should be kept:
- **Pairing and colour handling are correct.** The inert arms mirror the control in 40 of 40 pairs, which a colour bug would destroy.
- **Build integrity gates** (isolated patch round-trip, perft, bench signatures) were added after RAE v1 and work.
- **The frozen binaries reproduce:** SHA-256 matches, and S000's bench signature equals the build gate's 4,902,906 (§9).
- **CIA-001's parity checks:** persistent-reset versus fresh process 20/20, and DIAG versus competitive moves 992/992.

---

## 5. Mechanism taxonomy and duplicates

### 5.1 By the native quantity each arm modifies

| Native quantity | Arms |
|---|---|
| LMR integer depth, **+1 ply of reduction** | REDUCE (non-PV captures), MCV (root captures; inert), CONVERGE (root, MultiPV2; inert), MIRROR (non-PV quiets) |
| LMR integer depth, **−1 ply (relief)** | END (captures), EXPLORE (root; inert), DISSENT-G1/G2, GRADIENT, TRINITY bit 4, ANCHOR (quiets) |
| Move-count pruning quota | RESERVE-G1/G2, SENTINEL, TRINITY bit 2 |
| MovePicker ordering | DEFER and TRINITY bit 1 (captures); CONTEXT-G1/G2 and PRISM (quiet coefficients) |
| History bonus magnitude | CREDIT |
| Re-search / verification | REBOUND |
| Root selection (external Python policy) | PRESERVE (0 overrides), PRESSURE (1 override) |
| NNUE kernel throughput | FUSION-G1/G2 (search-identical by design) |

### 5.2 One hypothesis, eight arms

The hypothesis: continuation history deserves more weight relative to `mainHistory` than native `statScore` gives it. Native `statScore` = (2252·main + 1126·cont0 + 1093·cont1)/1024 (S000 `search.cpp:1346-1349`).

| Arm | How it relates to Gen2 DISSENT | Result |
|---|---|---|
| DISSENT-G1 | Gen2 fires on a subset of G1's nodes | +26.1 |
| DISSENT-G2 | — | +34.9 |
| TRINITY mask 4 | Behaviourally identical to Gen2 | not separately tested |
| GRADIENT | Same gate, different relief formula | −4.3 |
| MIRROR | Sign-flipped (extra reduction where main is favourable and contextual unfavourable) | −13.0 |
| CONTEXT-G2, PRISM | The predicate applied in ordering space | +8.7, +8.7 |
| SENTINEL | The predicate applied to RESERVE's pruning reserve | +8.7 |
| CONTEXT-G1 | Unconditional reweighting | −26.1 |

Under the shared hypothesis MIRROR should help too, because it also trusts contextual history more. Its −13.0 (z = −0.65) is not evidence of a restore/suppress asymmetry.

### 5.3 Precedents in LOBE's own history

| Recent arm | Earlier mechanism | Earlier outcome |
|---|---|---|
| DISSENT | QFLOW-1 (relief when main and continuation history disagree in sign); QREL-FLOW; FLOW-COMMITTEE (one ply restored on disagreement); FLOW-EQUILIBRIUM | −26.1; +43.7 → **−21.1 in confirmation**; +8.7; 0.0 |
| REBOUND | S019 R1 GAP: re-search at d+1 after a marginal completed reduced fail-low | Mean −7.57 cp against RANDOM's +2.77 cp; "no promotion" |
| ANCHOR | E018-A: one extra ply for a displaced, previously supported root candidate | One-position success; **0/48** holdout decisions changed |
| CREDIT | S019-H3 bonus dose sweep; H4B5 C100 certified history bonus | Non-monotonic; failed every utility gate (−1.125 / −4.25 cp) |
| MIRROR | (none — first extra-reduction test of the disagreement quadrant) | — |
| DEFER, RESERVE | (none direct) | — |

### 5.4 Interactions that complicate "one ply"

- **`priorReduction` hindsight** (S000 `search.cpp:867-870`). A patch that changes `d` also changes the child's `(ss-1)->reduction`.
  - Relief from 3→2 can cancel the child's `depth++`, for a net of 0 ply.
  - Extra reduction from 1→2 can trigger the child's `depth--`, for a net of −2 ply.
  - So a "one ply" dose is state-dependent in every LMR arm.
- **DEFER is not pure ordering.** Deferred captures get a higher `moveCount`, which means more LMR and more capture-futility pruning. That makes DEFER a soft REDUCE on the same population, and REDUCE scored 0.0 while active.
- **ANCHOR and DISSENT are mutually exclusive.** ANCHOR requires `statScore > 0` and DISSENT requires `statScore <= 0`.
- **CREDIT pushes `mainHistory` upward.** That moves moves out of the DISSENT / CONTEXT / PRISM region (`general < 0`) and into MIRROR's, so combining them would interact.

---

## 6. Answers to the seven questions

### 6.1 Why might DISSENT be working?

**It has not been shown to work.** The two estimates have z = 1.43 and 1.60; they are nested doses of one mechanism; and the mechanism's lineage includes a high-profile discovery that reversed on confirmation.

If a real effect exists, three hypotheses make different predictions:

| Hypothesis | Mechanism | Distinguishing prediction |
|---|---|---|
| **H-D1 informational nonlinearity** | `mainHistory` is a position-agnostic [colour][from-to] table, while continuation history is conditioned on the previous two moves. Native `statScore` is linear and weights main about 2×. In the disagreement quadrant the contextual signal may be more reliable, which is an interaction term the linear blend cannot express. | Survives a **matched-rate random-relief placebo**; the effect grows with relief dose (Gen1 ≥ Gen2); it persists at 1M nodes and at equal time. |
| **H-D2 budget artefact** | "Reduce less somewhere" helps at depth ~15 because LMR is tuned at ≥ 180+1.8 (S000 `search.cpp:76-83`). | The placebo performs as well as DISSENT; the effect shrinks at 1M nodes and at longer time controls. |
| **H-D3 noise** | — | A sequential test does not reject H0. Consistent with §4.2 and with the 10+0.1 lineage at 49.8%. |

The placebo is the decisive control. It keeps DISSENT's guards, replaces the history predicate with a deterministic hash coin, and calibrates the rate to DISSENT's measured firing rate. That requires a DISSENT DIAG counter build first, because the firing rate has never been measured.

### 6.2 Is DEFER identifying a genuine search inefficiency?

Not on present evidence.
- **Tournament:** +17.4 Elo, z = 0.78, p = 0.56.
- **Premise:** the RAE-001 premise ("exchange optimism") came out at +8.0 cp [−10.2, +31.3], which does not establish it.
- **Confound:** DEFER carries an implicit extra reduction (§5.4).

**RD-001 B2 tested the efficiency reading directly.** S000 and DEFER searched the 376 non-cohort diagnostic positions at fixed depth 12 and depth 16. Depth 16 averages about 153K nodes, the tournament scale.
- Depth 12: no difference.
- Depth 16: DEFER needed **more** nodes on 174 positions and fewer on 137 (sign test p = 0.041). The geometric-mean node ratio was 1.019 [0.983, 1.056].

If DEFER found cutoffs sooner, nodes-to-depth should fall. They did not, so the efficiency reading is not supported. Fixed-depth node counts mix ordering with pruning, so this does not show that DEFER is weaker.

B3 found DEFER changes 10.6% of 100K root moves, the fewest of the active candidates. DEFER remains a cheap, distinct mechanism and is worth one sequential test. It is second priority.

### 6.3 Does ANCHOR improve decisions beyond what native Stockfish would do?

**No evidence that it does.**
- **CIA-001** (1M search, 5M referee): −0.02 cp [−2.3, +2.3]; at 100K search, +0.21 cp.
- **The 12.23% "cutoff yield"** counts `value >= beta` after relief. Native search already re-searches any reduced fail-high at full depth (S000 `search.cpp:1375-1387`). ANCHOR's counterfactual contribution is therefore limited to nodes where the native reduced search would have failed low and the relieved one does not, and the counters cannot see that subset.
- **Native behaviour it counteracts:** after the TT move's child cuts off, native search already raises later siblings' reductions through `cutoffCnt` (S000 `search.cpp:1335-1336`). ANCHOR partly offsets that for moves 2–5 with positive `statScore`.
- **Precedent:** E018-A failed holdout.

Low priority. If pursued, test it first with CIA-002 randomized admission (§7.3), not with games.

### 6.4 Can CREDIT's reinforcement mathematics be normalized productively?

**Mathematically, yes. Scientifically, the premise needs evidence first.**

**Why it inflates rewards.** Measured inflation is 1.0436 at 100K and 1.0551 at 1M. Three causes:
1. The reference is an arithmetic-mean EMA of a strongly right-skewed cost. The floor is 1 node; the mean per eligible cutoff is about 20 nodes. So most cutoffs fall below 0.75 × mean and receive 272 or 288.
2. The tail penalty is capped at 224, while the mean grows linearly with the tail.
3. The neutral band [0.75, 1.5] is asymmetric in log space (−0.415 versus +0.585), which favours "up".

**A cleaner normalisation: a quantile-rank multiplier.**
- Formula: f = 256 + k·(½ − F̂_c(log C)).
- F̂_c is a per-bucket running empirical CDF, for example a 16-bin log₂ histogram with decay.
- Properties: E[f] = 256 exactly in stationarity, whatever the skew; symmetric; bounded by ±k/2.

Two further issues:
- **Stored values are not requested values.** The history update is nonlinear (gravity: `entry += b − entry·|b|/D`), so neutrality of the requested bonus does not mean neutrality of stored values. The stored-history instrumentation in `CIA-001/CREDIT_GEN2_DESIGN.md` is the right next step.
- **"Cheap cutoff = productive move" is unsupported.**
  - Subtree cost is dominated by child depth and TT state.
  - Cheap cutoffs are often refutations that are already cached.
  - Rewarding them more is a rich-get-richer loop.

Evidence so far: CIA-001 −1.32 cp [−3.7, +1.0] at 1M; −26.1 Elo; S019-H3 non-monotonic; H4B5 C100 negative.

**Recommendation:** fund no CREDIT-N/L/R games until two things hold:
1. Instrumentation shows the redistribution is reward-neutral in stored values.
2. A prespecified offline test shows cheap cutoffs predict later best-move status better than expensive ones.

### 6.5 Is there an asymmetry between restoring and suppressing search investment?

**There is a structural reason to expect one. The data cannot yet show it.**

**Structural argument.** In Stockfish LMR a reduced search that fails high is re-searched at full depth.
- **Over-relief** costs nodes, but its errors correct themselves.
- **Over-reduction** that produces a false fail-low discards the move silently; nothing re-searches it.
- **Prediction:** suppression arms have heavier downside tails; relief arms pay in node cost, which only shows up at equal time.
- **Complication:** the `priorReduction` hindsight rule is itself asymmetric (§5.4).

**Data.**
- Relief family: +2.5 ± 6.6.
- Suppression family: −4.2 ± 11.4 (2 arms).
- MIRROR against DISSENT is not a clean contrast: different quadrants, z = −0.65.

**A clean test is a three-level dose-response on one eligible population**, using DISSENT's guards:
- Arms: −1 ply, 0 (the OFF twin), +1 ply.
- Same predicate and same rate, so the slope and curvature identify the asymmetry directly.
- Run at fixed nodes and at equal time, because relief costs nodes.

### 6.6 Which intervention classes offer the greatest marginal computational value?

Every class has weak evidence. Ranked by prior plausibility, evidence and cost:

| Class | Examples | Evidence | Recommendation |
|---|---|---|---|
| Contextual LMR reweighting | DISSENT family | Most tested; all within noise; recent pool +4.6 ± 6.8; historical about 50% | One sequential test with a placebo — the cheapest decisive experiment available |
| Capture/quiet ordering | DEFER, PRISM, CONTEXT | DEFER: no nodes-to-depth gain (B2); PRISM ≈ CONTEXT-G2 | DEFER: one sequential test. Others: none. |
| TT-distrust relief | ANCHOR | CIA-001 null; precedent failed | CIA-002 first |
| Verification / re-search | REBOUND, S019 R1 | Consistently negative; flawed admission | Deprioritise |
| History-magnitude reshaping | CREDIT, H4B5, S019-H3 | Negative or non-monotonic | Deprioritise until §6.4 conditions are met |
| External probes / MultiPV | SCP | −17 to −26 Elo of harness cost with 0–1 useful overrides | Stop |
| Kernel throughput | FUSION, S016/S017 | No NPS gain measured | Only with same-core repeated timing |

**The greatest marginal value right now is not a mechanism.** It is the measurement stack — sequential tests, placebos, counters, an independent referee — which makes every later idea cheaper to judge.

### 6.7 What would be convincing evidence of better intelligence per CPU cycle?

**Operational definition:** at equal CPU time on pinned, identical cores, a frozen engine beats S000.

A convincing claim needs all of these:
1. A hash-frozen preregistration naming one hypothesis and one frozen binary.
2. A pentanomial GSPRT pass against S000 at fixed nodes, then at equal time at two time controls, on fresh openings.
3. A non-decreasing effect at the longer time control. Stockfish's own scaling notes make this essential.
4. A **failed placebo**: the matched-rate random intervention does not reproduce the gain.
5. NPS measured on pinned cores, with the equal-time result as the primary claim.
6. Replication on a second fresh cohort, and ideally a second machine.
7. A mechanism check: counters show the predicate fires as designed, and CIA-002 shows a local effect in the predicted direction.

**Summary statistic: the time-odds equivalence factor k.** This is the multiple of S000's time at which S000 ties the candidate, estimated from a short ladder of S000 time handicaps. k > 1 is "more intelligence per cycle", and it converts directly into a hardware-equivalent saving. Expect k to be only a few percent above 1 even for a real gain.

---

## 7. Productivity versus causation: the CIA programme

### 7.1 The five evidence levels

Levels 1–2 (activation, productivity) are what the programme has. Level 3 (counterfactual utility) has now been attempted once, by CIA-001, with a null result. Levels 4–5 have not been reached for any mechanism.

### 7.2 Lessons from CIA-001

The harness is well engineered: resumable, identity-checked, with parity tests. The **instrument is the limit**:
- **The referee is not independent.** It is S000 itself, restricted with `searchmoves`, at 1M/5M nodes.
- **Strict qualification failed.** Only 5–13 of 124 positions qualified per cell.
- **The referee disagrees with itself.** The 1M and 5M referees agree on the top move in only 75 of 124 positions.
- **The resulting ±2 cp CIs** are the same size as the effects of interest.

The cohort was also selected on disagreement *among the arms* and excludes S000, so it is the wrong population for arm-versus-S000 effects.

Recommendations for any CIA-001 successor:
1. **Use the CFA-style referee** already specified in `spec.md` §§9 and 31–32: fixed depths 26/28/30, exact scores, drift ≤ 15 cp, 512 MiB hash. Ideally use a different network or a multi-threaded run so the referee is less correlated with the arms.
2. **Sample unselected positions where the arm differs from S000.** B3 shows 40–72 per 376 positions at 100K.
3. **Report the referee's self-consistency** as an explicit noise floor.
4. **Preregister the cp threshold of interest**, with a power calculation, before running.

### 7.3 CIA-002: randomized admission

**Design.** For each eligible event, a deterministic coin u = H(position key, move, ply, seed) < p decides whether the intervention is applied or withheld.
- The DIAG build logs per event:
  - eligibility features and treatment
  - child value against alpha and beta
  - subtree nodes
  - whether a re-search was triggered
  - whether the move became best at that node and whether it reached the root PV
- Assignment is random given eligibility, so the treated-versus-withheld difference is an **unbiased estimate of the local causal effect**. It answers "would native have done it anyway?" without forking search state.
- TT and history side effects are shared by both groups within a search, so local estimates are slightly biased toward zero.

**Game-level arms** at p ∈ {0, ½, 1} give a dose-response; p = ½ also serves as a built-in partial placebo.

**Cost.** This fits the existing `lobe_cmra.h` counter framework and costs a DIAG build per mechanism, not a tournament.

### 7.4 CIA-003

Measure return — change in Elo or referee regret per change in nodes or time — only for classes in which CIA-002 finds a local effect. Validate on fresh positions and in games.

---

## 8. Recommendations and preregistration draft

### 8.1 Where to invest

| Decision | Item |
|---|---|
| **Fund now** | **SPRT runner:** a thin wrapper around fastchess that verifies fingerprints before and after the run. **Fresh-cohort generator:** explicit exclusions plus FEN deduplication, starting from `rd001-offline/exclusions-fen4.txt` (2,029 roots, sha256 `e52a6138…`). **DISSENT DIAG counter build.** Fix the FINAL audit macro. |
| **Test (primary)** | **DISSENT-G1-8c1a28c5.** It is the original, prospectively designed form and the superset of Gen2's firings (the larger dose). Gen2's boundary rule has no mechanistic rationale and was designed after Gen1's result. Testing one avoids multiplicity. The owner may choose Gen2 instead, but must do so before any data. |
| **Test (secondary)** | DEFER-bce8d827 |
| **Optional third** | ANCHOR-68f699a3. Better: wait for CIA-002. |
| **Control** | PLACEBO-RELIEF-v1: a matched-rate random relief. Needs a new build and separate approval. |
| **Do not fund** | CREDIT-N/L/R games; REBOUND variants; MultiPV/probe architectures; TRINITY-style combinations before single-arm confirmation; any further 80-game quartets; SENTINEL, PRISM, CONTEXT-G2 and RESERVE (all within noise, all duplicates). |

### 8.2 Preregistration draft — RD-001-CONF-A

**Not executed.** Requires owner approval, plus separate approval for the counter and placebo builds.

**Hypotheses.** One-sided, each against S000:
- H1: DISSENT-G1 > S000.
- H2: DEFER > S000.
- H3 (optional): ANCHOR > S000.

**Binaries.**
- Candidates: `LOBE-Arena/frozen-confirmation-v1`, verified against `confirmation-freeze.json` (sha256 `a343e2f1…`) before and after every session.
- Reference: S000 `dd1cad9c…`.

**Placebo (stage 3 only).**
- Uses DISSENT-G1's guards without the history predicate.
- Relief applies when H(key, move) mod 10⁶ < rate·10⁶.
- The rate equals DISSENT-G1's measured firing rate among guard-passing nodes, from the counter build, and is frozen before any games.

**Openings.**
- Fresh roots from `UHO_Lichess_4852_v1.epd` (2.63M records).
- New seed, recorded in the preregistration.
- The 2,029-root exclusion list applied; deduplicated by FEN4.
- At least 20,000 roots reserved per stage.
- The same opening sequence for every arm. Reserve the 960 unplayed `cmra-holdout.epd` roots for stage-2 replication.

**Stage 1 — fixed nodes.**
- **Conditions:** 100K nodes, 1 thread, 32 MiB hash, `SyzygyProbeLimit 0`, colour-reversed pairs (`-repeat`), no resign or draw adjudication, the same move cap as the earlier fastchess runs, fastchess sha256 `a7aa6762…`.
- **Test:** pentanomial GSPRT, elo0 = 0, elo1 = 5 (logistic Elo), α = 0.0167 per hypothesis (Bonferroni over 3; 0.025 if only 2), β = 0.05.
- **Expected length** with σ_pair ≈ 128 Elo:

| True effect | Expected games |
|---|---|
| 0 Elo | ≈ 7,500 |
| +5 Elo | ≈ 9,700 |
| +2.5 Elo (worst case) | ≈ 15,800 |

- **Hard cap:** 40,000 games per candidate. Reaching the cap counts as inconclusive.
- **Compute:** about 15 CPU-seconds per game, measured as 320 games in 799 s on 6 workers. That is about 30–65 CPU-hours per candidate, or 3–6 hours wall-clock at 12 concurrent games.

**Decision rules.**
- Rejecting H0 advances the candidate to stage 2.
- Accepting H0 stops that candidate: no retuning, no re-run, and the negative result is recorded.
- There is no pooling across candidates or stages.

**Stage 2 — survivors only.**
- (a) 1M nodes, same bounds.
- (b) Equal time at 10+0.1: P-cores only, at most 8 concurrent games, affinity pinned, fixed power plan, NPS parity recorded, same bounds.
- Passing both supports the claim "improvement at fixed nodes and at equal time under these conditions". A longer time control (for example 60+0.6) follows before any general claim.

**Stage 3 — mechanism attribution.** Candidate versus PLACEBO-RELIEF-v1 GSPRT (elo0 = 0, elo1 = 3).

**Integrity.**
- The preregistration's sha256 is recorded before the first game.
- PGN, per-move telemetry and build identities are archived.
- A crashed game invalidates its pair; the pair is re-played from the same opening.
- No mid-test changes.

**Why this replaces 6 × 1,000.** It costs more compute in the worst case, but it can actually resolve 5-Elo effects. It also stops early where the evidence is clear, and it tests mechanisms rather than leaderboard positions.

### 8.3 Hygiene

- Register every engine as `<NAME>-<GEN>-<patch sha8>` in `registry.csv`; never cite bare engine numbers.
- Pass explicit exclusion lists to every cohort sampler.
- Build DIAG twins with activation counters for the NEXUS and RAE arms before any further interpretation of their mechanisms.

---

## 9. New evidence produced by this review (RD-001 probes)

All probes are discovery only. They used the frozen binaries (SHA-256 verified first), 1 thread, 32 MiB hash, and `ucinewgame` plus `Clear Hash` before every search. Positions were the **376 CMRA diagnostic positions outside the CIA-001 cohort**; `cmra-holdout.epd` was never touched. Total cost was about 25 CPU-minutes, with every test under the 30-minute cap.

| Test | Result | Output |
|---|---|---|
| **B1** bench identity (`bench 32 1 100000 default nodes`) | S000 = **4,902,906**, matching the build gate. No candidate is inert: each differs on 49 of 51 positions, except SENTINEL (39/51). ANCHOR's 4,902,990 matches its CMRA gate. | `rd001-tests/B1-bench/report.json` |
| **B2** DEFER nodes-to-depth | Depth 12: ratio 1.002 (sign p = 0.63). Depth 16: total ratio 1.025, geometric mean 1.019 [0.983, 1.056]; more nodes on 174 positions, fewer on 137 (p = 0.041); same best move in 323 of 376. **No efficiency gain.** | `rd001-tests/B2-defer-depth/` |
| **B3** 100K root divergence from S000 (of 376) | DEFER 40; DISSENT-G1 56; DISSENT-G2 66; ANCHOR 68; CONTEXT-G2 68; PRISM 72; **SENTINEL 0** (373 of 376 searches identical to S000). Mean depth: S000 15.77 versus candidates 15.66–15.73. | `rd001-tests/B3-divergence-100k/` |
| **B3 control:** S000 at 99K and 101K nodes | Root move changes on 0 and 3 of 376 positions. Only 2–3 of each candidate's divergences fall on those budget-unstable positions. **Divergence reflects real tree changes, not stopping-point noise.** | `rd001-tests/B3-divergence-99000/`, `-101000/` |
| Mirrored-pair check (tournament PGNs) | MCV and FUSION-G1/G2: 40/40 pairs identical to the control (inert). REDUCE: 7/40. Every other arm: 0/40, so all were active in their games. SENTINEL is sparse on dense early positions but live in play. SCP's CONVERGE, EXPLORE and PRESERVE played 40/40 identical games. | `ledger.py` (asserted; `mirrored_pairs`, `scp_shared_identical` in `ledger.json`) |

---

## 10. Limitations of this assessment

**Probe limitations.**
- The probes cover 376 materially dense early positions.
- Fixed-depth node counts mix ordering with pruning effects.
- Root divergence measures activity, not quality.

**Sources not re-derived.**
- Historical 10+0.1 results come from branch summaries. I checked QFLOW-1 and the QREL-FLOW confirmation against the raw summaries; I did not re-derive the others.
- CIA-001 numbers come from the owner's `RESULTS.md` and `RESULTS_full-v1_analysis.txt`. I did not re-run `analyze.py`.

**Assumptions.**
- The effect-size prior (τ = 2–5 Elo) is background knowledge about Stockfish development, not a LOBE measurement. The shrinkage table shows the sensitivity to τ.
- Family pools are post hoc and assume independence between arms that in fact share openings.

**Not done.**
- No builds, so DISSENT's firing rate and the placebo remain unmeasured.

**Deviations from the RD-001 plan.**
1. Stored bootstrap CIs were checked to within one pair-score quantum (0.0125), not for exact equality. Each runner resamples pairs in its own order with its own RNG usage, and reproducing that would mean re-implementing six runners. All 24 rows are within tolerance.
2. The B3 control was added after B3, as a cheap check on my own initial interpretation. It falsified that interpretation: I had suspected divergence was mostly root instability.

---

## Appendix: reproduce

```powershell
# from any directory; no engines
py -3 -I C:/Users/walte/chessprogram/LOBE/Stockfish2LOBE/experiments/RD-001/ledger.py `
  --root C:/Users/walte/chessprogram --out C:/Users/walte/chessprogram/LOBE-Arena/rd001-offline

# probes (refuse to start if other stockfish processes are running; add --run to start engines)
$P = "C:/Users/walte/chessprogram/LOBE/Stockfish2LOBE/experiments/RD-001/probe.py"
$F = "C:/Users/walte/chessprogram/LOBE-Arena/frozen-confirmation-v1"
$E = "C:/Users/walte/chessprogram/LOBE-Arena/cmra-diagnostic.epd"
$O = "C:/Users/walte/chessprogram/LOBE-Arena/rd001-tests"
py -3 -I $P verify  --frozen-dir $F --positions $E --out $O
py -3 -I $P bench   --run --workers 8  --frozen-dir $F --out $O
py -3 -I $P depth   --run --workers 12 --depths 12,16 --frozen-dir $F --positions $E --out $O
py -3 -I $P diverge --run --workers 12 --frozen-dir $F --positions $E --out $O
py -3 -I $P diverge --run --workers 12 --engines S000 --nodes 99000  --frozen-dir $F --positions $E --out $O
py -3 -I $P diverge --run --workers 12 --engines S000 --nodes 101000 --frozen-dir $F --positions $E --out $O
```

**Output hashes (sha256)**

| File | sha256 |
|---|---|
| `rd001-offline/ledger.json` | `88377a2b…` |
| `rd001-tests/B1-bench/report.json` | `36ae1bd8…` |
| `rd001-tests/B2-defer-depth/summary.json` | `31ef5308…` |
| `rd001-tests/B3-divergence-100k/summary.json` | `18b2f395…` |
