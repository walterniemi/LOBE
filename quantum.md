# **LOBE — Operation Christmas Gambit**

## **Advanced chess engine research and quantum-inspired upgrades**

**Research update · November 30, 2026.** LOBE is testing whether a mobile chess engine can choose stronger moves with the computation already available on the customer's device. The two primary tests ask different questions. A 100,000-node limit measures the decisions reached with a fixed search budget. A 200 ms move limit measures the decisions a player can actually receive at the target speed.

**First result.** In the Round 3 control game, Black played `28...Qg6` and underestimated White's `29.d7`. At 100K nodes, both experimental builds switched Black's choice to `28...Re2`, the move preferred by a deeper Stockfish search. At 200 ms, all three builds still chose `28...Qg6` in both runs. E010 remains experimental. The most informative next test is to follow the continuation after `29.d7` and find where its evaluation changes. [Native results][e010-results] · [Search trace][cf-trace]

## **1. Current GitHub assessment**

This document lives on `main`. The experiment, patches and evidence below are recorded on `research/stockfish-e000` at [commit `48fc463`][research-commit].

| Research component | What it provides |
| --- | --- |
| E000 and E001 | Pinned official Stockfish 19 baseline, native correctness checks and the archived 40-game control match |
| F001 and F002 | PGN replay from each game's starting position, fixed-node or fixed-time benchmarks and optional scored UCI lines |
| F003 | A diagnostic C++ patch that follows one specified root move and opponent reply |
| F004 | A frozen Stockfish referee that scores all three builds' choices under matched conditions |
| E010 | Two alternative C++ patches, a ten-position corpus, a serial comparison runner and position-level results |
| E017 | A specification for learning from shallow search trajectories and an offline target for grading them |

[Research roadmap][research-roadmap] · [Experiment protocol][protocol] · [Baseline evidence][e000]

## **2. Baseline and measurement conditions**

The native research baseline is official Stockfish 19 at `edb0d9db6731067ec50ce619ff372b463bc4dd5d`. All E010 builds used the same NNUE network, compiler, machine and settings. The screen ran on Linux x86-64 with one engine thread, 32 MiB hash, MultiPV 1 and pondering disabled. Fresh game state was used for each search. Actual node counts and elapsed times are retained with each choice. [Full build details and hashes][e010-results]

LOBE's current application uses a separate Stockfish-web smallnet build. Native timing is the first measurement in this program. Browser and iPhone latency, memory, thermal behavior and playing strength still require device measurements.

# **Part I — Proposed engine upgrades and first results**

## **3. Ten research experiments**

The original E003–E009 proposals remain in the research roadmap. E010–E019 explore feature interactions, search allocation and learning on classical hardware.

| ID | Experiment | Current use or research question |
| --- | --- | --- |
| E010 | Quantum Interference Move Ordering (QIMO) | First native comparison complete. Does combining two pawn features improve move ordering? |
| E011 | Quantum-Inspired Branch Allocation (QIBA) | Proposed. Which root or near-root branch benefits most from additional search? |
| E012 | Tactical Correlation Network (TCN) | Explore offline labels for relationships such as pins, overloaded defenders and promotion support using Visual Why. |
| E013 | Recursive Threat Resonance (RTR) | Optional decay variant within E003 Threat Persistence Memory. Compare against remembering a single reply. |
| E014 | Search Entropy Optimization (SEO) | Deferred. Compare entropy with simpler signals such as score gap or move instability. |
| E015 | Hamiltonian Tactical Field (HTF) | Deferred. Test whether sparse interactions improve tactical move ranking. |
| E016 | Quantum Tunneling-Inspired Search (QTS) | Proposed. Revisit a specific pruning or reduction decision under a fixed budget. |
| E017 | Search Trajectory Prediction (STP) | Collect shallow trajectories now. Train and validate a predictor on a larger independent corpus. |
| E018 | Adaptive Computational Reflex (ACR) | Proposed intervention test. Can acting on an alert improve the chosen move within the deadline? |
| E019 | Recursive Self-Optimization (RSO) | Proposed offline tuning of parameters with independent validation. |

## **4. E010 — Quantum Interference Move Ordering (QIMO)**

Stockfish's existing move-ordering architecture already uses main history, pawn history, continuation history, low-ply history, checks and penalties for moving pieces into threats. E010 asks whether a specific *combination* of features deserves extra priority. [Pinned move-ordering code][movepick]

The original motivation was a fixed-phase amplitude model. For real features and weights its expansion is

$$
I(m)=\left|\sum_k w_k x_k(m)e^{i\theta_k}\right|^2
=\sum_k w_k^2 x_k(m)^2+2\sum_{i<j} w_i w_j x_i(m)x_j(m)\cos(\theta_i-\theta_j).
$$

For two features with fixed phases, the cross term is one constant times their product. Binary features let us try that idea with one extra integer addition when both are present. The first screen used hand-chosen constants. A later experiment could test whether sharing phase parameters across *multiple* feature pairs generalizes to unseen positions.

For example, two weighted feature values of 0.80 and 0.70 at a relative phase of 30° give 1.130 from their squares and about 2.100 after adding the cross term. These illustrative values are separate from the ordering constants below. The original QIMO-C through QIMO-E proposals cover phase-derived coefficients, offline fitting and selective activation.

### The move-ordering experiment

After `28...Qg6`, White's `29.d7` advances a passed pawn to the seventh rank and attacks the rook on e8. White's queen on d4 protects d7. The two tested features are the pawn advance and the attack on a rook or queen. Queen support gives the chess context and is outside the scoring rule.

| Build | Bonus for a normal quiet pawn push, in move-ordering points |
| --- | --- |
| Stockfish 19 (E000) | Original ordering |
| Additive control | +256 for a passed pawn reaching its relative seventh rank and +256 for a pawn push attacking an enemy rook or queen |
| Interaction | Both additive terms, plus another 256 when the same push satisfies both conditions |

The coefficients were fixed before scoring. The two patches are alternatives against the same upstream commit. [Experiment specification and build commands][e010-spec]

### What each build chose

Nine discovery positions came from the archived control games. Two of those positions are consecutive decisions in CF001. A tenth, constructed position tests the danger of blindly prioritizing the motif. Each build searched each position once at 100K nodes and twice at 200 ms. Build order rotated by position and reversed on the second timed pass.

| Position and budget | Stockfish 19 | Additive control | Interaction |
| --- | --- | --- | --- |
| Black before move 28, 100K nodes | Qg6 | Re2 | Re2 |
| Black before move 28, both 200 ms runs | Qg6 | Qg6 | Qg6 |
| White after 28...Qg6, 100K and both 200 ms runs | d7 | Rd3 | d7 |
| Constructed control where 1.d7? allows 1...Re1#, all runs | h4 | f4 | g4 |

Black's 100K improvement already appeared with the additive terms. The extra interaction term mattered when White was asked for a reply. It recovered the original engine's `29.d7` after the additive control switched to `29.Rd3`. In independent 10M-node forced searches, the common referee reported **+448 cp for d7 and +97 cp for Rd3**, a **351 cp** difference from White's perspective. That measures two moves in one position. [All ten positions and scored choices][screen-data] · [Deep reference checks][cf-trace]

The referee budget also changed the verdict on Black's move. The unrestricted stock referee chose `Qg6` at 2M nodes and `Re2` at 10M. At 10M its forced score for `Qg6` was −453 cp. Its score of −97 cp for `Re2` carried a **lower-bound** flag, so the exact gap is unresolved. Across the ten-position screen, only two or three positions per build yielded a numeric signed evaluation loss at 100K after bound handling. General playing strength remains unmeasured. [Referee results][e010-results]

## **5. E011 — Quantum-Inspired Branch Allocation (QIBA)**

Stockfish's alpha-beta architecture prioritizes branches according to expected search utility using sophisticated heuristics.

I propose investigating an additional uncertainty-aware allocation mechanism.

For a candidate move $m$, the proposed allocation rule is $A(m)=f(Q_m,U_m,T_m,C_m)$.

| Variable | Meaning |
| --- | --- |
| $Q_m$ | Estimated move quality |
| $U_m$ | Uncertainty in the evaluation |
| $T_m$ | Tactical consequences |
| $C_m$ | Estimated cost of further investigation |

The aim is to prioritize searches where additional information has high potential decision value.

### **Experimental computational allocation**

One proposed 100K-node trial reserves 5,000 nodes for a targeted recheck and leaves 95,000 for normal search. E006 proposes the recheck. E011 would decide which branch receives it. Start at root and near-root nodes, count all search work inside the same limit and measure elapsed time on the target build.

## **6. E012 — Tactical Correlation Network (TCN)**

The proposed classical dependency model takes inspiration from entanglement. Visual Why's tactic detectors could first label examples offline, so we can measure which piece relationships are informative before charging their detection cost to each search.

Chess pieces cannot always be meaningfully evaluated independently. Their relationships often determine whether a tactical mechanism succeeds or fails.

Lightweight bitboard features could encode the following relationships.

- Overloaded defenders.
- Pinned defensive pieces.
- X-ray attacks.
- Promotion support.
- Removal of defenders.
- Discovered attacks.
- Interdependent mating threats.

Stockfish already recognizes many such relationships through NNUE and search. The research opportunity is to determine whether inexpensive explicit relationship features improve search prioritization beyond what Stockfish already knows.

## **7. E013 — Recursive Threat Resonance (RTR)**

E013 extends E003 Threat Persistence Memory with a decaying score for an opponent reply. The simpler control remembers one previous reply. The proposed decay rule weights recent evidence $E_t(m)$ against the prior threat score.

$$
R_t(m)=\lambda R_{t-1}(m)+(1-\lambda)E_t(m).
$$

In the original *forced* `28...Qg6` search, White's `d7` appeared in the principal variation at depth 3 after 95 nodes. At depth 12 the line began with `b3`, at depth 20 with `Rd3`, and at depth 21 with `d7` again. The later *unrestricted* search replayed the archived game history and let Black choose freely. Those are distinct searches. The full-history trace in §10 records what happened on one visit to `d7`. [Original case file][cf-case] · [Full-history trace][cf-trace]

For either E003 variant, retain the full position key, reply, depth, bound, evaluation and age. Check legality on reuse and use the stored reply to order a fresh search. [Threat-memory specification][e003]

## **8. E014 — Search Entropy Optimization (SEO)**

This deferred experiment would estimate the uncertainty among competing moves. Given move weights $p_i$, its proposed measure is

$$
H=-\sum_i p_i\log_2 p_i.
$$

| Illustrative distribution | Move 1 | Move 2 | Move 3 | Move 4 |
| --- | ---: | ---: | ---: | ---: |
| One dominant candidate | 85% | 7% | 5% | 3% |
| Several competing candidates | 28% | 26% | 24% | 22% |

These hypothetical weights illustrate how the measure behaves. A live experiment would have to define and validate how it obtains them inside the search budget.

The research objective is to identify when further search might meaningfully change the decision.

One complication is that low entropy does not necessarily mean high confidence. A shallow search can be confidently wrong. Therefore, entropy must be combined with historical instability, search depth, evaluation margins and tactical signals.

We should also compare it with simpler alternatives, such as the evaluation gap between the first and second candidate.

# **Part II — Advanced search intelligence**

## **9. E015–E019 implementation strategies**

| Experiment                             | Proposed implementation                                      | Primary test                      |
| -------------------------------------- | ------------------------------------------------------------ | --------------------------------- |
| **E015 Hamiltonian Tactical Field**    | Sparse pairwise interaction model using bitboard features    | Tactical move ranking             |
| **E016 Tunneling-Inspired Search**     | Bounded relaxation of one specific pruning or reduction rule | Recovery of missed tactical moves |
| **E017 Search Trajectory Prediction**  | Predict deep-search regret from shallow-search telemetry     | Out-of-sample prediction accuracy |
| **E018 Adaptive Computational Reflex** | Lightweight classifier controlling experimental activation   | Fixed-time Elo and CPU cost       |
| **E019 Recursive Self-Optimization**   | Offline parameter tuning and independent validation          | Reproducible Elo improvements     |

Of these, **E017 and E018 may ultimately be among our most important experiments.**

Rather than manually decide when every experimental heuristic should activate, we could collect evidence and learn which conditions predict search failures.

### **E017 — Search Trajectory Prediction**

The E010 runner collects shallow scored UCI lines. E017 uses those trajectories to predict how much evaluation a short-budget decision will lose according to the frozen referee. Data collection and the target definition are in place. Training a predictor requires a larger corpus. [E017 specification][e017]

| Available to a live predictor before its decision deadline | Quantity measured offline |
| --- | --- |
| Changes of best move, score swings with bound flags, replacement of the expected opponent reply, nodes spent so far | Signed loss between the deep referee's preferred move and the short-budget choice, both searched under matched forced-root budgets |
| Candidate diagnostic features for later study include LMR fail-high rate, move-ordering rank, correction-history magnitude and TT hit rate | Mates, missing scores and bounds are tracked separately from numeric CP loss |

For a proposed 200 ms policy that reserves 20 ms for a recheck, the predictor may see only events available by 180 ms. Later iterations, deep scores, subsequent game moves and outcome annotations stay outside its inputs. Split the data by opening pair or game family before selecting features. On held-out games, compare the predictor with a simple move-change or score-swing rule at the same alert rate. A compact integer predictor remains a possible deployment design.

### **E018 — Adaptive Computational Reflex**

E018 asks a separate question. On the same frozen set of alerts, run ordinary search and a particular targeted recheck under the original deadline. Grade both selected moves with the same referee and record the elapsed time. A predictor can correctly flag a risky position even when the chosen recheck fails to help. This experiment measures the value of acting on the alert. It carries forward the feedback principle behind the earlier Primordia Reflex Core proposal.

# **Part III — Improvements to the existing research infrastructure**

## **10. Five infrastructure upgrades**

| ID | Upgrade | Current status |
| --- | --- | --- |
| F003 | Internal Search Telemetry | Implemented for a selected root move and reply in a diagnostic C++ build |
| F004 | Independent Reference Oracle | Implemented with a frozen common referee, binary hashes and separate forced-root searches |
| F005 | Search Failure Atlas | Proposed classification of recurring errors |
| F006 | Computational Cost Profiler | Native throughput and elapsed time recorded for E010. Broader device profiling is proposed. |
| F007 | Automated Experiment Comparison | The E010 runner compares three builds. General experiment selection remains proposed. |

### **F003 — Internal Search Telemetry**

The diagnostic build follows a supplied pair of UCI moves. For CF001 the pair is `h6g6 d6d7`. The trace records move rank, transposition-table hits and cutoffs, quiet pruning, nominal and searched depths, re-searches and returned score bounds. Use the release build to measure speed. [Trace and invocation][forensics]

At 100K nodes the diagnostic and release builds agreed on Black's move, its score (−116 cp), and the actual count of 100,025 nodes. The reported line began `28...Qg6 29.Rd3`. During iteration 14, one visit ordered `d7` sixth, searched it to depth 13 against a nominal depth of 12, and returned 315 against an alpha of 334. Those last two values are internal search units. The upper bound meant this visit could not promote `d7` above the current choice. Other visits had different windows and depths. [Recorded events][cf-trace]

**Next diagnostic.** Follow the replies to `d7` inside that search and compare them with the deeper line that favors the push. Find the first continuation where the shallow search accepts a defense or returns a bound that changes the choice. That observation can guide a specific ordering, pruning or re-search experiment.

### **F004 — Independent Reference Oracle**

For candidate comparisons, the runner starts a separate stock referee process and records both binary hashes. The referee makes an unrestricted deep choice, then evaluates that move and each distinct short-budget choice at the same forced-root node limit with fresh search state. The E010 runner shares each forced result across builds that selected the same move. It preserves sign, score perspective, mate values and bound flags. Only comparable centipawn scores produce a numeric difference. [Benchmark runner][runner] · [Three-build comparison][compare]

Use `--reference-engine` and `--reference-nodes` to select the frozen referee and budget. The optional `--iterations` flag retains shallow scored UCI lines. The reported score and its bound come from the same line for the returned move.

### **F005 — Search Failure Atlas**

Every consequential error should be investigated and classified.

| Category | Potential failure mechanism           |
| -------- | ------------------------------------- |
| S01      | Poor move ordering                    |
| S02      | Excessive search reduction            |
| S03      | Premature pruning                     |
| S04      | Horizon effect                        |
| S05      | Evaluation instability                |
| S06      | Transposition memory loss             |
| S07      | Missed quiet tactical move            |
| S08      | Underestimated promotion threat       |
| S09      | Overestimated positional compensation |
| S10      | Budget exhaustion                     |

These categories are hypotheses. Assign a cause to a case only when an internal trace or a controlled intervention supports it.

The resulting dataset could become one of our most valuable research assets. It would allow us to optimize against recurring failure mechanisms rather than individual chess positions.

### **F006 — Computational Cost Profiler**

Measure more than nodes per second.

| Measurement                        | Importance |
| ---------------------------------- | ---------- |
| CPU time per node                  | Critical   |
| Fixed-time playing strength        | Critical   |
| Median and 95th percentile latency | Critical   |
| Peak memory usage                  | High       |
| NNUE evaluation count              | High       |
| Cache misses                       | High       |
| Battery consumption                | High       |
| Thermal throttling                 | High       |
| WASM versus native performance     | High       |

In the native screen, each build ran ten node-limited searches and twenty timed searches. Elapsed time includes UCI handling and reset. The 200 ms column therefore includes time outside the engine's move budget.

| Native build | Median nodes/s at 100K | Median elapsed at 200 ms | 95th percentile elapsed at 200 ms |
| --- | ---: | ---: | ---: |
| Stockfish 19 | 968,144 | 205.1 ms | 218.3 ms |
| Additive | 962,192 | 205.1 ms | 206.8 ms |
| Interaction | 1,016,986 | 205.4 ms | 210.6 ms |

These measurements describe one Linux x86-64 host. The baseline, both candidates and the diagnostic build each passed starting-position perft at depths 1–4 and Kiwipete at depth 3. Three runner regression tests passed, covering score alignment with the chosen move, independent forced searches and bound handling. [Native measurements and verification][e010-results]

# **Part IV — C++ architecture**

## **11. Where the enhancements fit**

| Source file | Experimental integration |
| --- | --- |
| `movepick.cpp` | E010 adds the quiet pawn bonuses here. E004 and E012 could use the same scorer. |
| `search.cpp` | F003 traces selected visits here. Proposed E003, E005, E006, E011, E013, E014 and E016 would affect search decisions. |
| `search.h`, `history.h` | Possible bounded state and learned history features |
| `tt.cpp` | E008 replacement experiments |
| `evaluate.cpp` | Possible later evaluation research |
| `bitboard.h`, NNUE, `position.cpp`, `movegen.cpp` | E010 reuses existing board, evaluation and move-generation machinery. |

Stockfish makes several pruning decisions before its main late-move reduction search. A trace needs to distinguish a skipped move, a reduced search, a deeper re-search and a completed search that returns an unfavorable bound. The CF001 excerpt illustrates the last case. [Pinned search implementation][search-src] · [Pinned move picker][movepick]

## **12. Research files and reproduction**

| Location on the research branch | Contents |
| --- | --- |
| `upstream/stockfish/` | Frozen official baseline |
| [Patch directory][patches] | Independent additive and interaction patches and the F003 diagnostic patch |
| [E010 specification][e010-spec] | Commands to build the candidates and run the ten-position screen |
| [Discovery positions][corpus] and [position-level results][screen-data] | Replayable positions, move choices, forced scores, bounds, node counts and elapsed times |
| [CF001 case file][cf-case] and [trace excerpt][cf-trace] | Initial forced search, unrestricted full-history replay and deeper checks |
| [E017 specification][e017] | Shallow features, offline target, deadline and holdout protocol |

The proposed failure atlas, trained models and device profiles would extend these research files as evidence accumulates.

# **Part V — Execution strategy**

## **13. Recommended implementation order**

1. **Trace the continuation after `29.d7`.** The current trace identifies where to look. Compare shallow and deep continuations before changing another ordering weight.
2. **Test whether the mechanism recurs.** Look for other game families where a reply appears early and then loses priority or receives an unfavorable bound. Include ordinary positions and plausible pawn pushes that fail tactically.
3. **Collect E017 trajectories alongside those searches.** Freeze independent games before feature selection. Test whether a simple shallow signal can predict costly decisions before the response deadline.
4. **Test one intervention on the flagged positions.** Depending on the trace, candidates include the E003 remembered reply, an E005 reduction adjustment or an E006/E011 branch recheck. Evaluate E018 at the same time budget after its trigger is chosen.
5. **Advance candidates on independent evidence.** Use fresh paired openings at 10+0.1 for a competitive screen when a patch improves short-budget decisions. Measure browser and iPhone latency, memory and thermal behavior before a product decision. E019 offline tuning and combined-patch tests come after individual comparisons.

## **14. LOBE's competitive objectives**

| Parameter | Research target |
| --- | --- |
| Baseline | Unmodified official Stockfish 19, identical NNUE, one thread, 32 MiB hash |
| Diagnostic budget | 100,000 nodes per decision |
| Product budget | 200 ms per decision, with actual elapsed time reported separately |
| Competitive objective | +10 to +25 Elo at short budgets, with +50 as a stretch goal |
| Customer hardware | Existing on-device compute |

A +25 Elo difference corresponds to an expected score of about 53.59% across wins, draws and losses. E001 was a baseline control match. The E010 screen measured move choices and native timing; an independent candidate match is still needed for an Elo estimate. [Research protocol][protocol]

## **15. The long-term LOBE intelligence architecture**

The long-term design connects search research to LOBE’s lessons on the customer’s device.

### **Classical Intelligence**

Stockfish 19 · NNUE · Alpha-beta · Bitboards

### **Quantum-Inspired Intelligence**

Interference · Correlation · Branch allocation

### **Recursive Intelligence**

Threat persistence · Resonance · Search trajectories

### **Adaptive Intelligence**

Computational reflex · Learned activation · Optimization

### **Educational Intelligence**

Explain · Demonstrate · Teach · Personalize

**Customer's device**

Local computation

This would bring together several of our previous research directions in symbolic intelligence, motif relationships, recursive memory and adaptive computational control, but within an environment where their effectiveness can be objectively measured.

Chess gives us something particularly valuable: a competitive and reproducible framework for testing intelligence.

The immediate product question is whether LOBE can recognize a costly search decision early enough to improve its move within 200 ms. E010 supplied a reproducible case, F003 exposes the search that produced it, and F004 makes the next candidate directly comparable.

[research-commit]: https://github.com/walterniemi/LOBE/commit/48fc463154b16cdebd625736f5578d6676250a2d
[research-roadmap]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/ROADMAP.md
[protocol]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/EXPERIMENT_PROTOCOL.md
[e000]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/evidence/e000.json
[e010-results]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/experiments/E010/RESULTS.md
[e010-spec]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/experiments/E010/SPEC.md
[screen-data]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/experiments/E010/screen.jsonl
[corpus]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/experiments/E010/discovery.jsonl
[cf-trace]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/case_files/CF001/04-full-history-trace.json
[cf-case]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/case_files/CF001-threat-rediscovery.md
[e003]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/experiments/E003-TPM/SPEC.md
[e017]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/experiments/E017/SPEC.md
[forensics]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/forensics/README.md
[compare]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/benchmarks/compare_e010.py
[runner]: https://github.com/walterniemi/LOBE/blob/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/benchmarks/benchmark_runner.py
[patches]: https://github.com/walterniemi/LOBE/tree/48fc463154b16cdebd625736f5578d6676250a2d/research/engine/patches
[movepick]: https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/src/movepick.cpp#L195-L250
[search-src]: https://github.com/official-stockfish/Stockfish/blob/edb0d9db6731067ec50ce619ff372b463bc4dd5d/src/search.cpp#L1157-L1412
