# **LOBE — Computational Failure Archaeology (CFA)**

### **Complete research architecture, experimental protocol and predictive intelligence development plan**

**Primary objective: increase chess decision quality per unit of computation by identifying, explaining and predicting consequential search deficiencies.**

The plan you supplied makes an important methodological improvement over S019: it requires us to establish the existence of a computational problem before designing a mechanism to correct it. It also introduces successful-search controls, which are essential for determining whether a predictor can discriminate valuable opportunities from ordinary search behavior.&#x20;

Pasted text(20261203-185103).txt



I would retain the entire three-session structure and expand it into a formal research program with explicit mathematical definitions, telemetry requirements, causal tests, computational limits and promotion criteria.

This is a design specification only. Nothing below requires immediate implementation or modification of Stockfish.

# **PART I — Scientific foundations**

## **1. The central research hypothesis**

At a constrained computational budget, a chess engine may fail to discover decision-critical information because its search resources are allocated according to imperfect heuristics.

Our hypothesis is that some of these failures:

- Occur repeatedly across independent position families.
- Possess recognizable computational signatures.
- Can be predicted using information available before the failure occurs.
- Can be corrected economically without increasing the total computational budget.

All four propositions must be investigated independently.

The fourth is particularly important. Finding a better move by adding more computation is not necessarily computational intelligence. Finding it by reallocating the computation already available is much closer to LOBE's objective.

## **2. The CFA architecture**

## **CFA — Computational Failure Archaeology**

Evidence-driven predictive intelligence

Stage 01

**Evidence acquisition**

Establish the chess facts and reproduce native behavior

Stage 02

**Computational autopsy**

Reconstruct how the preferred move was lost

Stage 03

**Causal verification**

Change one event while preserving the total budget

Stage 04

**Predictive discrimination**

Recognize valuable corrections before outcomes occur

Stage 05

**Selective intervention**

Apply the smallest justified computational correction

Stage 06

**Resource validation**

Demonstrate decision utility at equal nodes and equal time

Every stage has a separate acceptance gate.

An interesting computational signature does not automatically justify a predictor. A successful predictor does not automatically justify a live intervention. A successful fixed-node intervention does not automatically justify deployment.

## **3. The five dimensions of computational intelligence**

| Dimension      | Mathematical question                                    |
| -------------- | -------------------------------------------------------- |
| Observability  | Can we measure the relevant computational event?         |
| Causality      | Does modifying that event change the outcome?            |
| Predictability | Can its consequences be anticipated before intervention? |
| Utility        | Does the modification improve decision quality?          |
| Economics      | Is the improvement worth its computational cost?         |

S019 established observability and controllability for specific history transformations. H4B5 failed to establish sufficient predictive utility.

CFA is designed to investigate the missing dimensions rather than repeating the same reinforcement experiments.

## **4. Mathematical objective**

Let:

- \\(s_t\\) represent the computational state at search event \\(t\\).
- \\(a\\) represent a possible corrective action.
- \\(B\\) represent the total search budget.
- \\(m_0\\) represent the baseline's final move.
- \\(m_a\\) represent the final move after intervention.
- \\(V_R\\) represent the independent referee evaluation from the original mover's perspective.

The realized decision gain is:

\\[ \Delta V(s,a;B)=V_R(m_a)-V_R(m_0) \\]

We define the expected intervention utility:

\\[ \boxed{ U(s_t,a)= \mathbb E[\Delta V\mid s_t,a] -\lambda\mathbb E[\Delta T\mid s_t,a] -\rho\mathbb E[(-\Delta V)\_+\mid s_t,a] } \\]

The three components represent expected decision improvement, computational cost and downside risk.

The optimal policy may choose to abstain:

\\[ \pi^\*(s_t)= \arg\max\_{a\in\mathcal A(s_t)\cup\\{0\\}} U(s_t,a) \\]

where action \\(0\\) preserves native Stockfish behavior.

**Abstention is an intelligent decision when the expected correction value is insufficient.**

Initially, we will report these three components separately rather than inventing optimal values for \\(\lambda\\) and \\(\rho\\).

# **PART II — Experimental populations**

## **5. Establish six distinct evidence populations**

The greatest danger would be to combine historical losses, intervention regressions and independent validation positions into one dataset and treat them as equivalent evidence.

They serve different scientific purposes.

| Population                           | Initial size      | Purpose                                            |
| ------------------------------------ | ----------------- | -------------------------------------------------- |
| H4B5 regression calibration          | 1                 | Validate our diagnostic methodology                |
| OTA CORE                             | 9 roots           | Discover native search deficiencies                |
| Successful-search controls           | 12 families       | Measure false alarms and unnecessary interventions |
| Additional Arena positions           | Up to 12 families | Expand discovery only if necessary                 |
| New predictor-development population | 24 families       | Test predictive discrimination                     |
| Fresh fixed-node validation          | 48 families       | Establish independent decision utility             |

A separate 48-family population would be reserved for the eventual 200 ms validation.

The later populations are proposed reservations, not immediate experimental workloads.

### **Evidence separation**

**Calibration**

1 families

Understand intervention-induced damage

**OTA discovery**

9 families

Identify native deficiencies

**Successful controls**

12 families

Identify false alarms

**Predictor development**

24 families

Test predictive information

**Fixed-node validation**

48 families

Test independent utility

**Equal-time validation**

48 families

Test mobile economics

### **5.1 Existing H4B5 data**

We can reuse the completed H4B5 development population as an observational and diagnostic resource.

It already contains:

| Available evidence           | Quantity |
| ---------------------------- | -------- |
| Development families         | 48       |
| Native observations          | 13,583   |
| Actionable opportunities     | 593      |
| Active C100 interventions    | 61       |
| Changed final decisions      | 11       |
| Distinct graded alternatives | 10       |

These positions are no longer independent confirmation data for hypotheses developed from them.

The original 24-family H4B5 validation partition and 24-family holdout remain sealed.

### **5.2 Successful-search controls**

This is one of the strongest additions in your plan.

Suppose a late, heavily reduced move is implicated in three native search failures. We need to know whether the same behavior occurs frequently in positions where the baseline makes a satisfactory decision.

Select controls from previously recorded positions using comparable:

| Matching variable             | Purpose                                     |
| ----------------------------- | ------------------------------------------- |
| Search iteration              | Similar depth of investigation              |
| Requested and effective depth | Comparable reduction conditions             |
| Move ordering rank            | Comparable candidate priority               |
| Remaining node budget         | Comparable intervention opportunity         |
| Position phase                | Reduce opening/endgame imbalance            |
| Move type                     | Quiet, capture, promotion or checking move  |
| Search window                 | Comparable alpha-beta context               |
| Referee-qualified baseline    | Establish a satisfactory reference decision |

A satisfactory baseline means it is not materially inferior to the examined alternatives under the referee protocol. It does not mean the baseline has been proven objectively optimal.

Crucially, a successful baseline position is not automatically a negative intervention label. We still need a counterfactual replay to determine whether correcting the suspicious event would help, harm or make no difference.

# **PART III — CFA-I: Computational calibration**

## **6. Case study: H4B5-060-18**

Our first investigation is not an attempt to improve Stockfish.

It is an attempt to understand how our previous intervention made it worse.

### **Calibration case — h4b-060-18**

Native baseline

# **a3a4**

GAP intervention

# **e1e6**

-72 cp-66 cp-60 cp-54 cp-48 cpD26D28D30

**Qualified regression**

# **−54 cp**

Referee gap drift: 15 cp. Meets the existing convergence tolerance.

We already know the endpoints. We do not yet have a complete causal explanation connecting them.

## **7. Reconstruct the causal chain**

**Native computational state**

Identical OFF and GAP search history before intervention

**Certified intervention**

First eligible GAP event; rejection margin = 0

**Continuation history update**

Identify exact memory coordinate and numerical transformation

**Downstream memory consumption**

Find the first consequential search use of the modified entry

**Search allocation divergence**

Identify which ordering, reduction or cutoff decisions changed

**Chess continuation**

Determine what evidence favored a3a4 over e1e6

**Final decision regression**

Independent referee confirms −54 cp

Our target is the earliest **consequential divergence**, not merely the first changed telemetry value.

For example, a history entry changing from 1,000 to 1,250 is an intervention. It becomes a consequential search event only when the engine consumes that information and changes a search decision.

### **7.1 Required comparisons**

| Comparison                               | Question                                              |
| ---------------------------------------- | ----------------------------------------------------- |
| OFF versus observation-only              | Does instrumentation preserve native behavior?        |
| OFF versus GAP                           | Where does the first search decision diverge?         |
| Original history versus modified history | What numerical state changed?                         |
| Candidate node allocation                | Which moves gained or lost computation?               |
| Candidate depth progression              | Which line received additional or insufficient depth? |
| Principal variations                     | What chess evidence was discovered or missed?         |

After the first divergence, the two search trees may evolve differently. We must align later events by meaningful search context, not assume that the same event ordinal represents the same computation.

### **7.2 The calibration success standard**

CFA-I is complete when we can produce a documented account containing:

1. The exact intervention identity.
2. The earliest observable consequential divergence.
3. The supported downstream computational mechanism.
4. The chess explanation for the regression.
5. Any missing evidence required to establish causality.

If the existing traces do not support all five, we explicitly identify the missing links.

We do not invent a causal explanation merely because the initial and final outcomes are known.

# **PART IV — CFA-II: Native search failure archaeology**

## **8. Establish the nine OTA CORE roots**

Before analyzing possible deficiencies, each OTA root receives a provenance and reproduction gate.

| Required information          | Verification                                         |
| ----------------------------- | ---------------------------------------------------- |
| Original position             | Complete FEN and move history                        |
| Historical engine             | Exact source and executable identity                 |
| Neural network                | SHA-256 identity                                     |
| Played move                   | Historical result                                    |
| Native baseline move          | Independently reproduced                             |
| Referee-preferred alternative | Legal and independently evaluated                    |
| Evaluation gap                | Material and stable                                  |
| Computational budget          | Original budget and 100K target, distinguished       |
| Engine options                | Threads, hash, tablebase settings and initialization |

Only a reproduced miss from the pinned native baseline can qualify as evidence of a native Stockfish deficiency.

If a historical loss occurred with a modified engine, or at a substantially different search budget, we retain it as a sensitivity case rather than silently attributing the deficiency to Stockfish.

## **9. Root qualification**

A native decision miss qualifies for computational archaeology when:

\\[ L_i=V_R(m\_{\mathrm{preferred}}) -V_R(m\_{\mathrm{baseline}}) \\]

satisfies:

\\[ L_i(D30)\geq25\ \mathrm{cp} \\]

with:

\\[ \max_d L_i(d)-\min_d L_i(d)\leq15\ \mathrm{cp} \\]

for exact, non-mate evaluations at:

\\[ d\in\\{26,28,30\\} \\]

These preserve our existing referee thresholds.

A mate-score comparison requires a separate explicit classification rather than an artificial centipawn conversion.

| Native loss classification         | D30 gap                                    |
| ---------------------------------- | ------------------------------------------ |
| No material deficiency established | 0–24 cp                                    |
| Material deficiency                | 25–74 cp                                   |
| Major deficiency                   | 75+ cp                                     |
| Unresolved                         | Insufficient, bounded or unstable evidence |

Here, deficiency means a missed referee-preferred alternative at the tested computational budget. It does not establish an intrinsic defect in the engine.

## **10. The computational autopsy table**

The nine OTA roots will each receive a completed record in the following format.

| Root        | Reproduced? | Stable referee loss | Suspected cause | Causal status |
| ----------- | ----------- | ------------------- | --------------- | ------------- |
| OTA CORE 01 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 02 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 03 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 04 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 05 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 06 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 07 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 08 | Pending     | Pending             | Unclassified    | Unresolved    |
| OTA CORE 09 | Pending     | Pending             | Unclassified    | Unresolved    |

These are schematic row identifiers, not the actual repository case IDs. I have not inspected the nine OTA root records during this design session.

Every root must receive a disposition, including roots that fail reproduction or do not contain sufficient evidence.

We cannot selectively discard inconvenient cases.

# **PART V — The computational failure taxonomy**

## **11. Nine primary failure classes**

CFA-F01

Move ordering

**Late candidate discovery**\
The superior alternative enters meaningful search too late.

CFA-F02

Depth allocation

**Excessive search reduction**\
A reduced search fails to expose critical information.

CFA-F03

Selective verification

**Premature pruning**\
A cutoff or pruning condition excludes valuable evidence.

CFA-F04

Predictive convergence

**Convergence instability**\
Evaluation appears stable or adequate before changing materially.

CFA-F05

Resource intelligence

**Resource misallocation**\
Inferior alternatives consume disproportionate search resources.

CFA-F06

Evaluation intelligence

**Evaluation deficiency**\
Critical evidence is reached but its chess value is misestimated.

CFA-F07

Selective extension

**Horizon limitation**\
The decisive continuation lies beyond the investigated depth.

CFA-F08

Predictive memory

**Memory interference**\
Consumed TT or history information adversely redirects computation.

CFA-F09

Additional observation

**Incomplete explanation**\
Available evidence cannot distinguish competing causes.

These classes are not mutually exclusive.

For example, memory interference could worsen move ordering, which could cause late discovery, which could ultimately produce a horizon limitation.

We therefore distinguish the **upstream mechanism**, the intermediate computational consequences and the final failure manifestation.

## **12. Causal signatures and competing explanations**

| Failure class    | Required signature                                                   | Competing explanation to exclude                |
| ---------------- | -------------------------------------------------------------------- | ----------------------------------------------- |
| F01: Ordering    | Preferred move delayed while meaningful budget is consumed elsewhere | Move would still fail under earlier ordering    |
| F02: Reduction   | Specific reduction suppresses discovery of a critical continuation   | Normal full-depth search would also miss it     |
| F03: Pruning     | Identifiable pruning event prevents relevant evidence acquisition    | Pruned line is irrelevant to the final decision |
| F04: Instability | Observable pre-decision trajectory predicts later material change    | Ordinary harmless score fluctuation             |
| F05: Allocation  | Reallocation recovers a better move at the same budget               | Improvement merely requires additional nodes    |
| F06: Evaluation  | Critical continuation reached but consistently misvalued             | Unresolved tactical or search issue             |
| F07: Horizon     | Critical chess resource appears only beyond investigated depth       | Correction is prohibitively expensive           |
| F08: Memory      | Specific consumed memory input changes a consequential decision      | Correlated but noncausal history activity       |

A reduction, cutoff or low history score is normal Stockfish behavior. None constitutes a failure in isolation.

A computational deficiency becomes interesting when we can demonstrate that correcting a particular event yields a better final decision within the same resources.

# **PART VI — CFA observability architecture**

## **13. The search-event record**

We should reuse S019 infrastructure wherever possible, but we need a broader view of the computational lifecycle.

The new conceptual telemetry schema contains eight groups.

| Group        | Fields                                                                                       |
| ------------ | -------------------------------------------------------------------------------------------- |
| Identity     | Position ID, family ID, iteration, event ordinal, position key, root move, current move, ply |
| Ordering     | Candidate rank, ordering stage, TT priority, capture/quiet classification                    |
| Depth        | Nominal depth, requested depth, effective depth, reduction, extension                        |
| Bounds       | Alpha, beta, returned score, bound type, PV/non-PV status                                    |
| Resources    | Nodes before/after, budget remaining, elapsed time, root-candidate node attribution          |
| Memory       | TT hit, TT depth and bound, consumed history values, relevant update identity                |
| Control flow | Pruning reason, cutoff reason, re-search eligibility, re-search execution                    |
| Outcome      | Root leadership, principal variation, final move, termination reason                         |

The exact source locations and available fields must be verified against the pinned engine source before implementation.

## **14. Root candidate lifecycle**

For each relevant root move, construct a trajectory across iterative deepening.

### **Illustrative candidate lifecycle**

Hypothetical example — not measured OTA results

| Iteration | Preferred move order | Reduction | Budget used |
| --------- | -------------------- | --------- | ----------- |
| D8        | 12                   | 2 ply     | 8%          |
| D9        | 15                   | 3 ply     | 15%         |
| D10       | 19                   | 3 ply     | 27%         |
| D11       | 17                   | 3 ply     | 44%         |
| D12       | 14                   | 2 ply     | 68%         |
| D13       | 5                    | 1 ply     | 91%         |

The example suggests late discovery, but several explanations remain possible. The preferred move could have been legitimately rejected at earlier depths, or an important tactical continuation could have remained beyond the reduced search horizon.

This is why a lifecycle trace must lead to a controlled causal replay rather than directly to a conclusion.

## **15. Search allocation metrics**

For each root move \\(m\\), define its cumulative computational investment:

\\[ N(m,t)=\sum\_{j\leq t}n_j(m) \\]

Its share of total root-attributed search effort is:

\\[ A(m,t)= \frac{N(m,t)} {\sum_kN(k,t)} \\]

Root-attributed counts must use nonoverlapping intervals so that recursive descendant nodes are not counted repeatedly.

Additional measurements include:

| Metric                        | Meaning                                                    |
| ----------------------------- | ---------------------------------------------------------- |
| First consideration           | When the candidate initially enters search                 |
| First nominal-depth search    | When the candidate receives an unreduced investigation     |
| Leadership duration           | How long the move remains preferred                        |
| Rejection frequency           | How often its search fails to exceed the relevant bound    |
| Reconsideration frequency     | How often it receives renewed investigation                |
| Remaining budget at discovery | Computational resources still available                    |
| Allocation displacement       | Nodes gained or lost by competing moves after intervention |

## **16. Search trajectory stability**

We should measure convergence without assuming that instability is beneficial.

For comparable observations of candidate \\(m\\), define a finite score-change statistic:

\\[ D_t(m)= \frac{1}{k-1} \sum\_{j=t-k+2}^{t} |v_j(m)-v\_{j-1}(m)| \\]

This statistic is appropriate only where the scores are meaningfully comparable.

Alpha-beta search bounds are not necessarily exact evaluations. A sequence of fail-low upper bounds cannot safely be interpreted as a sequence of exact candidate scores.

Therefore, convergence analysis must preserve:

- Exact versus bounded evaluations.
- Search depth and window.
- Score perspective.
- Mate-score status.
- Principal-variation changes.

We may eventually discover that bound transitions are more informative than numerical score volatility.

## **17. Instrumentation correctness**

The observatory must satisfy the following invariants before its evidence is accepted.

| Invariant                            | Requirement                                             |
| ------------------------------------ | ------------------------------------------------------- |
| Legal behavior                       | Identical perft results                                 |
| Native disabled mode                 | Exact historical benchmark parity                       |
| Observation-only mode                | Identical final move, normalized UCI trace and nodes    |
| Additional recursive searches        | Zero                                                    |
| Additional TT probes for observation | Zero                                                    |
| History mutations                    | Zero                                                    |
| Position modifications               | Zero                                                    |
| Trace overflow                       | Explicit failure, never silent truncation               |
| Event accounting                     | Reconciled counters and node attribution                |
| Source provenance                    | Recorded commit, build flags, binary and network hashes |

I propose a tiered telemetry system:

| Level | Information captured                                        |
| ----- | ----------------------------------------------------------- |
| L0    | Native behavior, instrumentation disabled                   |
| L1    | Root candidate lifecycle                                    |
| L2    | Reductions, re-searches, pruning and memory consumption     |
| L3    | Targeted descendant-level trace for one suspected mechanism |

We begin with the least expensive observation level capable of resolving the question.

This avoids collecting another enormous volume of data simply because we can.

# **PART VII — Causal counterfactual experiments**

## **18. The central causal test**

For a suspected computational event \\(e\\), compare:

\\[ \operatorname{Search}(s,B) \\]

against:

\\[ \operatorname{Search}(s,B\mid do(e=a)) \\]

Both searches receive the same nominal computational budget.

The second changes only the specified local search decision. Normal downstream consequences are allowed to propagate.

Our objective is to determine:

\\[ \tau_e(B)=V_R(m_a)-V_R(m_0) \\]

This represents the realized effect of correcting that event in the specified position.

It does not yet establish a general intervention policy.

## **19. Available diagnostic interventions**

| Suspected mechanism     | Smallest proposed counterfactual        | Constraint                     |
| ----------------------- | --------------------------------------- | ------------------------------ |
| Late discovery          | Advance one candidate in root ordering  | One targeted ordering change   |
| Excessive reduction     | Restore one ply of reduced depth        | One specified search event     |
| Premature pruning       | Bypass one identified pruning decision  | No global pruning disablement  |
| Convergence instability | Verify one uncertain candidate          | Bounded verification           |
| Resource misallocation  | Redirect candidate search effort        | Same total root budget         |
| Evaluation deficiency   | Compare critical descendant evaluations | Diagnostic only initially      |
| Horizon limitation      | Extend one suspected continuation       | One bounded extension          |
| Memory interference     | Suppress one identified consumed input  | No global history modification |

These are possible interventions, not a development backlog. Only the mechanism supported by the archaeology becomes eligible for implementation.

## **20. The three-way causal comparison**

**OFF**

Native search behavior

# **100K**

Nodes

**SHAM**

Observation and event matching without modification

# **100K**

Nodes

**CORRECT**

One specific causal intervention

# **100K**

Nodes

OFF and SHAM must reproduce the same search behavior.

CORRECT must match the native search prefix up to the intervention, reach the intended event and apply the specified modification exactly once.

At this stage, CORRECT may be informed by the referee-preferred move. That makes it an oracle-assisted diagnostic intervention, not a deployable predictor.

## **21. Measuring computational displacement**

Every corrective intervention must identify where its additional search work came from.

### **Fixed-budget resource allocation laboratory**

Illustrative redistribution of 100,000 nodesNodes redirected toward the overlooked candidate

**Native allocation**

55K

15K

30K

**Counterfactual allocation**

49K

21K

30K

Original leader

Overlooked candidate

Other candidates

Total search budget

# **100,000**

Reallocated computation

# **6%**

Real search allocation changes are not necessarily this clean. Actual work displacement must be measured rather than assumed.

At equal nodes, extra work on one candidate must generally be paid for by less work elsewhere.

This creates a potential downside: correcting a promising candidate might prevent discovery of an even better move.

Our referee must grade the actual returned decision, not merely whether the targeted candidate improved its evaluation.

## **22. Causal confidence classification**

| Level | Scientific evidence                                                     |
| ----- | ----------------------------------------------------------------------- |
| C0    | No supported diagnosis                                                  |
| C1    | Suspicious computational signature observed                             |
| C2    | Signature and plausible chess explanation identified                    |
| C3    | Specific counterfactual changes the suspected event                     |
| C4    | Counterfactual produces a qualified decision improvement at equal nodes |
| C5    | Same mechanism reproduces across independent families                   |

I propose requiring C4 evidence in at least three independent discovery families before investing in a general predictor for that mechanism.

This is deliberately stronger than discovering three similar-looking traces.

The criterion authorizes predictor investigation, not a claim that the mechanism will generalize.

# **PART VIII — Building genuine predictive intelligence**

## **23. The prediction problem**

Once we identify a recurring deficiency, we must define exactly what the engine is predicting.

Suppose CFA identifies excessive reduction as the strongest recurring mechanism.

The predictive question becomes:

> At the moment a particular search reduction is about to occur, can LOBE recognize whether restoring one ply is likely to improve the final root decision within the original computational budget?

The same structure applies to ordering, pruning, memory and convergence.

## **24. The causal prediction boundary**

Future observations may become training labels. They must never enter the live predictor's feature vector.

This is a non-negotiable architectural requirement.

A predictor operating before a reduction cannot use that reduction's eventual returned score. A predictor operating after rejection may use the returned score, but it is then solving a different problem.

## **25. Candidate predictive features**

We preserve the following potential feature groups but do not automatically use all of them.

| Feature group         | Candidate measurements                        |
| --------------------- | --------------------------------------------- |
| Search position       | Iteration, ply, root rank                     |
| Reduction context     | Nominal depth, proposed reduction             |
| Computational reserve | Remaining nodes and elapsed time              |
| Candidate history     | Earlier visits, rejections, leadership        |
| Search evidence       | Earlier exact scores and valid bounds         |
| Candidate competition | Current leader and observed contender margins |
| Memory state          | Already-consumed TT/history information       |
| Chess structure       | Capture, check, promotion, phase              |
| Convergence           | Earlier depth-to-depth evaluation changes     |

The first predictor should use no more than a few features with a clear causal relationship to the identified mechanism.

I would favor a deterministic rule or a small regularized statistical model over a neural network.

The goal is explanatory and computationally inexpensive prediction.

## **26. The intervention outcome labels**

For a tested opportunity, classify its causal outcome:

\\[ Y_e= \begin{cases} +1 & \text{qualified material improvement}\\\ 0 & \text{no material decision difference}\\\ -1 & \text{qualified material regression}\\\ ? & \text{unresolved or untested} \end{cases} \\]

We also preserve the numerical decision gain rather than collapsing everything into classifications.

Importantly, an opportunity that was observed but never corrected does not have a known intervention-utility label.

S019 collected hundreds of actionable opportunities, but most were never tested counterfactually. We must not treat those untested events as negative examples.

## **27. The false-alarm problem**

A computational deficiency can have a recognizable signature while still being too rare to justify a live intervention.

### **Predictive intelligence — base-rate laboratory**

Hypothetical 10,000 eligible events. Not experimental data.

Genuinely beneficial opportunities

**2%**



Predictor sensitivity

**80%**



False-positive rate

**10%**



Beneficial opportunities detected

# **160**

Unnecessary interventions

# **980**

Beneficial opportunities missed

# **40**

Correct abstentions

# **8,820**

Precision — fraction of authorized interventions that are genuinely beneficial

# **14.04%**

7.1 interventions authorized per beneficial opportunity detected.

This demonstrates why sensitivity alone cannot establish intelligence.

A predictor might recognize 80% of genuinely beneficial opportunities and still authorize mostly unnecessary work if its false-positive rate is excessive.

This is particularly relevant to chess search because most native pruning and reduction decisions are intentional and computationally useful.

## **28. The observation-only predictor experiment**

The predictor initially operates in shadow mode.

It can:

- Observe native search state.
- Calculate a prediction.
- Record which event it would correct.
- Estimate the associated computational expenditure.

It cannot modify the search.

After the selection schedule is frozen, separately authorized counterfactual replays establish whether its selected opportunities actually possess decision utility.

The native search and the shadow predictor must produce identical search outcomes before these counterfactuals begin.

## **29. Predictive comparison architectures**

| Architecture | Purpose                                                            |
| ------------ | ------------------------------------------------------------------ |
| OFF          | Native decision baseline                                           |
| PREDICT      | Frozen proposed selector                                           |
| RANDOM       | Random eligible opportunity with comparable intervention allowance |
| ORACLE       | Hindsight-informed diagnostic upper benchmark on tested actions    |

The oracle is not a fair deployable competitor. It indicates what may be recoverable when we already know where to intervene.

RANDOM must not receive an artificial disadvantage. We should freeze its seed, eligibility rules, matching procedure and treatment of same-event selections.

For the initial shadow-mode study, retrospective matched RANDOM is acceptable as a scientific control. Any later live random policy must operate without future trajectory information.

## **30. Predictor development criteria**

For a proposed 24-family shadow study, I would require the following before recommending a fresh live validation.

| Criterion                                         | Proposed minimum |
| ------------------------------------------------- | ---------------- |
| Independent qualified improvements                | 2 families       |
| Qualified major regressions                       | 0                |
| Qualified material regressions                    | ≤ 1              |
| Risk-adjusted gain over RANDOM                    | Positive         |
| Material direct comparisons favoring PREDICT      | ≥ 2 families     |
| Complete evaluation of selected changed decisions | 100%             |
| Predictive inputs available at decision time      | 100%             |
| Maximum authorized intervention                   | One per root     |

We report family-weighted utility, intervention precision, coverage, unresolved outcomes and the false-positive burden.

If there are too few distinct matched comparisons to assess discrimination, the study is inconclusive rather than successful.

These are screening gates. Even passing them does not establish general superiority.

# **PART IX — Referee methodology**

## **31. Preserve independent decision grading**

We should reuse our established S019-F/H4B5 successor-referee methodology rather than develop another evaluation system.

| Parameter              | Configuration                         |
| ---------------------- | ------------------------------------- |
| Referee                | One pinned executable                 |
| Network                | Pinned NNUE                           |
| Threads                | 1                                     |
| Hash                   | 512 MiB                               |
| MultiPV                | 1                                     |
| Depth checkpoints      | 26, 28, 30                            |
| Tablebase probing      | Disabled                              |
| Search node/time limit | None, apart from operational watchdog |
| Score perspective      | Original mover                        |
| Maximum gap drift      | 15 cp                                 |

Prefer reusing the exact referee binary that graded H4B5 if we are comparing with those archived outcomes. Any different referee is treated as a separate evaluation reference.

## **32. Blind grading and uncertainty**

Every changed root decision creates a successor comparison.

Tasks are deduplicated by position history and move, assigned deterministic identities, and evaluated without exposing their intervention labels to the grading stage.

| Outcome               | Treatment                                  |
| --------------------- | ------------------------------------------ |
| Unchanged move        | Exact relative gain of zero                |
| Abstention            | Exact relative gain of zero                |
| Qualified improvement | Record measured gain                       |
| Qualified regression  | Record measured loss                       |
| Unresolved comparison | Preserve numerical observations separately |
| Missing grading task  | Block promotion                            |

For continuity with H4B5, I propose retaining the −75 cp unresolved-outcome penalty as a risk-accounting convention.

It is not an estimate of the true decision loss.

We do not automatically search unresolved comparisons deeper simply to rescue a failed experiment.

# **PART X — Independent validation**

## **33. Fresh fixed-node validation**

Once a predictor and corrective action are frozen, evaluate them on 48 previously unused families.

| Parameter                                 | Frozen configuration                 |
| ----------------------------------------- | ------------------------------------ |
| Position families                         | 48                                   |
| White/Black balance                       | 24/24                                |
| Node budget                               | 100,000                              |
| Threads                                   | 1                                    |
| Hash                                      | 32 MiB                               |
| Primary comparison                        | Frozen candidate versus native OFF   |
| Secondary comparison                      | RANDOM with matched action allowance |
| Maximum interventions                     | One per root                         |
| Unresolved penalty                        | −75 cp                               |
| Predictor modifications during validation | Prohibited                           |

The original H4B5 validation and holdout remain excluded.

The new population must be selected before observing candidate outcomes.

## **34. Advancement criteria**

We can retain the successful methodological discipline of H4B5 even though its tested policy failed.

| Criterion                                      | Required |
| ---------------------------------------------- | -------- |
| Qualified gain divided by all 48 families      | ≥ +2 cp  |
| Risk-adjusted mean                             | ≥ +2 cp  |
| Independent qualified improvements             | ≥ 3      |
| Material regressions                           | ≤ 1      |
| Major regressions                              | 0        |
| Improvement/regression ratio                   | ≥ 2:1    |
| Predictor advantage over RANDOM                | ≥ +1 cp  |
| Material direct comparisons favoring predictor | ≥ 2      |
| Complete grading                               | 100%     |

Additionally, report bootstrap confidence intervals, family-level paired comparisons and leave-one-family-out sensitivity.

These are engineering advancement thresholds, not sufficient statistical proof of improved Elo.

We should not change them after examining validation results.

# **PART XI — Computational economics and mobile validation**

## **35. Measure the entire cost of intelligence**

H4B5 taught us that the cost of applying an intervention may be negligible compared with the cost of finding an opportunity.

Define:

\\[ T\_{\mathrm{intelligence}}= T\_{\mathrm{observation}}+ T\_{\mathrm{features}}+ T\_{\mathrm{prediction}}+ T\_{\mathrm{certification}}+ T\_{\mathrm{correction}} \\]

The downstream search trajectory may also change its computational characteristics.

We must therefore measure the actual end-to-end runtime difference, not assume the sum of instrumentation counters perfectly represents CPU cost.

| Cost category          | Required measurements                     |
| ---------------------- | ----------------------------------------- |
| Discovery              | All observed opportunities                |
| Feature calculation    | Operations and frequency                  |
| Prediction             | All predictor evaluations                 |
| Rejected opportunities | Work expended without intervention        |
| Certification          | Successful and unsuccessful attempts      |
| Correction             | Additional local search work              |
| Displacement           | Changes in downstream search allocation   |
| Total cost             | CPU time, elapsed time and returned nodes |

## **36. Lean implementation performance targets**

| Metric                                    | Initial target |
| ----------------------------------------- | -------------- |
| Median matched-node runtime overhead      | ≤ 3%           |
| 95th-percentile overhead                  | ≤ 10%          |
| Dynamic allocations in predictor hot path | 0              |
| External inference dependencies           | 0              |
| Unbounded correction loops                | 0              |
| Per-root intervention allowance           | 1              |

These are design targets for a future production implementation, not requirements imposed on the diagnostic observatory.

The ultimate criterion is decision utility under equal time.

## **37. The 200 ms mobile experiment**

### **LOBE's operating constraint**

**Native Stockfish**

# **200 ms**

All computation allocated by native search

**Predictive LOBE**

# **200 ms**

Search, detection, prediction and correction

**Target device validation**

ARM64 · Actual device timing · Controlled thermal conditions

The approximate 100K-node operating point is useful for laboratory experiments. Actual nodes achievable in 200 ms will depend on the device and engine configuration.

For the equal-time validation, I propose:

| Parameter           | Configuration                                      |
| ------------------- | -------------------------------------------------- |
| Position families   | 48 fresh families reserved in advance              |
| Time allowance      | 200 ms per root                                    |
| Repetitions         | 3 paired repetitions                               |
| Threads             | Identical between engines                          |
| Search order        | Balanced and reproducibly randomized               |
| Hash initialization | Identical documented policy                        |
| Thermal state       | Controlled and recorded                            |
| Engine architecture | Native target-device build                         |
| Primary metric      | Referee-graded returned-move quality               |
| Secondary metrics   | Nodes, CPU time, elapsed time, deadline compliance |

The three repetitions measure runtime and outcome variability; they do not turn 48 families into 144 independent statistical observations.

Deadline overruns must be recorded. A move returned after the permitted deadline cannot silently count as a successful 200 ms result.

At equal time, we should not subtract a second artificial runtime penalty from the primary decision-quality outcome. The deadline already charges the predictor for its computational overhead.

## **38. Tournament authorization**

A tournament becomes appropriate only after a frozen candidate demonstrates favorable independent fixed-node and equal-time results.

The tournament should then answer a genuine remaining question:

**Does the measured improvement in individual decisions translate into improved practical playing strength?**

Use paired games on fresh openings, color reversal, identical resources and a predefined statistical stopping procedure.

No tournament is proposed for CFA-I, CFA-II or CFA-III.

# **PART XII — Complete engineering architecture**

## **39. Proposed modular organization**

This is the conceptual module structure for future implementation, not a request to create all modules immediately.

| Module                        | Responsibility                                   | Implementation phase |
| ----------------------------- | ------------------------------------------------ | -------------------- |
| CFA Evidence Registry         | Pin and classify all historical evidence         | CFA-I                |
| CFA Trace Reader              | Normalize existing search telemetry              | CFA-I                |
| CFA Divergence Analyzer       | Locate meaningful OFF/intervention differences   | CFA-I                |
| CFA Root Registry             | Track nine OTA roots and reproduction status     | CFA-II               |
| CFA Candidate Lifecycle       | Reconstruct per-move computational trajectories  | CFA-II               |
| CFA Failure Classifier        | Assign evidence-supported failure categories     | CFA-II               |
| CFA Control Matcher           | Identify comparable successful searches          | CFA-II               |
| CFA Counterfactual Controller | Execute one precisely targeted correction        | CFA-III, conditional |
| CFA Predictive Observatory    | Record prediction decisions without intervention | Later, conditional   |
| CFA Referee Adapter           | Reuse blinded successor grading                  | As needed            |
| CFA Utility Evaluator         | Calculate family-weighted utility and risk       | Later, conditional   |
| CFA Economics Evaluator       | Measure total computational expenditure          | Throughout           |
| CFA Promotion Controller      | Apply frozen advancement criteria                | Throughout           |

Most early modules should be offline analysis tools rather than changes to Stockfish's search implementation.

## **40. Data architecture**

**Immutable evidence archives**

Source commits · Binaries · Networks · Position histories

**Raw computational events**

Search telemetry

**Independent evaluations**

Referee evidence

**Family-level computational autopsy**

Observed facts separated from causal hypotheses

**Counterfactual evidence**

One intervention · Same resource budget

**Predictive features**

Available before action

**Utility labels**

Measured after action

**Frozen predictive policy**

Independent testing only after scientific qualification

Predictive features and realized outcome labels must remain logically separated throughout the pipeline.

# **PART XIII — Computational expenditure and stopping rules**

## **41. Budget the first three sessions**

We should extract as much knowledge as possible from our existing archives before executing additional searches.

I propose the following conservative ceilings.

| Investigation                       | Maximum new 100K searches | Nominal nodes |
| ----------------------------------- | ------------------------- | ------------- |
| CFA-I calibration                   | 4                         | 400K          |
| Nine OTA roots, OFF/OBS             | 18                        | 1.8M          |
| Twelve successful controls, OFF/OBS | 24                        | 2.4M          |
| Bounded causal comparisons          | 24                        | 2.4M          |
| **Initial program maximum**         | **70**                    | **7.0M**      |

The 24 causal searches allow up to twelve targeted interventions and twelve corresponding sham or control replays.

If the original evidence supplies the necessary information, we need not consume the full allocation.

### **Research expenditure comparison**

H4B5 independent experiment

**21.81M**

CFA initial three-session ceiling

**7.00M**

H4B5 actual independent search nodes versus proposed CFA nominal ceiling. Excludes deep referee searches, compilation and correctness benchmarks.

If historical OTA reproduction requires budgets other than 100K, that expenditure must be accounted for separately rather than silently folded into this limit.

New deep referee tasks will be deduplicated and reviewed separately. I propose retaining the 24-task review threshold.

## **42. Conditional expansion**

If the nine OTA CORE roots do not reveal a sufficiently recurring mechanism, we may inspect up to twelve additional already-recorded Arena position families.

The additional OFF/OBS ceiling would be:

\\[ 12\times2\times100{,}000 =2.4\text{ million nodes} \\]

This is a separately authorized expansion, not part of an automatic research loop.

Arena position selection must not rely solely on whether the engine lost the game. We need decision-level evidence, including relevant successful positions from wins and draws.

## **43. Scientific stopping rules**

| Observed result                                   | Required response                                             |
| ------------------------------------------------- | ------------------------------------------------------------- |
| Historical baseline cannot be reproduced          | Investigate provenance; exclude from native-deficiency counts |
| Referee preference is unstable                    | Mark unresolved                                               |
| Traces cannot distinguish competing explanations  | Add only the missing observation                              |
| Nine roots show unrelated mechanisms              | Expand discovery modestly or stop                             |
| Three similar signatures but no causal recoveries | Do not build a predictor                                      |
| Causal recoveries occur only with extra nodes     | Do not claim equal-budget improvement                         |
| Predictor fires frequently on sound searches      | Investigate false-positive burden                             |
| Predictor fails independent discrimination        | Archive the rule                                              |
| Live intervention fails fixed-node utility        | Do not advance                                                |
| Fixed-node gain disappears at 200 ms              | Do not deploy                                                 |
| Equal-time advantage survives                     | Consider paired tournament evaluation                         |

We are protecting against both premature abandonment and indefinite continuation.

A documented negative result completes an investigation.

# **PART XIV — The three-session execution plan**

## **44. CFA-I — Calibration and closure**

**Mission:** Establish a reliable computational diagnostic methodology.

**CFA-I research checklist**

0/6

Record the completed H4B5 verdict alongside its preregistered protocol

Recover archived OFF and GAP traces for h4b-060-18

Verify the precise intervention identity and referee preference

Identify the first consequential search divergence

Trace the affected candidate allocation and chess continuation

Document supported causes, competing explanations and missing evidence

Deliverable: one annotated computational regression autopsy.

Completion does not require us to pretend that the full causal chain is recoverable from existing telemetry.

## **45. CFA-II — Native deficiency discovery**

**Mission:** Identify where the unmodified engine repeatedly leaves decision value unexplored.

**CFA-II research checklist**

0/7

Locate and verify all nine OTA CORE roots

Establish historical engine and network provenance

Verify referee preferences and stability

Reproduce the native baseline decisions

Reconstruct the lifecycle of the baseline and preferred candidates

Select twelve comparable successful-search controls

Classify every root and quantify recurring signatures

Deliverable: a nine-root computational failure atlas, with successful-control comparisons.

This session determines which area of predictive intelligence deserves investment.

## **46. CFA-III — Causal verification and selection**

**Mission:** Select one computational deficiency and determine whether a predictive correction is scientifically justified.

**CFA-III research checklist**

0/8

Identify the strongest recurring failure mechanism

Specify the exact causal event and competing explanations

Freeze one bounded counterfactual correction

Compare OFF, SHAM and CORRECT under the same node budget

Test comparable successful positions for unnecessary correction

Independently grade changed decisions

Formulate a pre-decision predictive hypothesis or document why none qualifies

Reserve fresh families before developing any live policy

Deliverable: **one falsifiable predictive intelligence hypothesis, or a scientifically supported decision not to build one yet.**

# **PART XV — Master research decision controller**

## **47. Evidence-to-intelligence progression**

**Gate 1 — Native failure**

Material, stable and reproduced decision deficiency

Pass: Advance to next gate

Fail: Archive or resolve provenance

**Gate 2 — Recurrence**

At least three independent families with a common mechanism

Pass: Advance to next gate

Fail: Expand observation modestly

**Gate 3 — Causality**

Targeted same-budget correction recovers decision value

Pass: Advance to next gate

Fail: Reject or refine diagnosis

**Gate 4 — Predictability**

Pre-decision features discriminate valuable corrections

Pass: Advance to next gate

Fail: Archive predictive hypothesis

**Gate 5 — Generalization**

Fresh 100K validation passes utility and risk criteria

Pass: Advance to next gate

Fail: Suspend intervention

**Gate 6 — Economics**

Decision advantage survives at 200 ms

Pass: Consider tournament validation

Fail: Do not deploy

This controller prevents us from building increasingly elaborate architectures before the preceding scientific question has been answered.

## **48. Hypothetical outcomes of the nine-root investigation**

### **What if the evidence points in different directions?**

Recurring late move discovery

Recurring excessive reduction

Recurring evaluation instability

Recurring memory interference

Recurring resource misallocation

No recurring supported mechanism

**Research direction: Predictive Reduction Intelligence**

Predict which proposed reduction risks concealing material evidence, then test restoration of one ply at the specified event.

These are conditional research paths, not conclusions about the OTA roots.

# **PART XVI — The broader Primordia connection**

## **49. From reinforcement to computational metacognition**

There is a considerably more interesting conceptual architecture emerging from this research.

Traditional search asks:

\\[ \text{Which move has the greatest evaluated value?} \\]

Predictive computational intelligence asks:

\\[ \text{Which computation is most valuable to perform next?} \\]

These are different optimization problems.

The second requires a system to reason about the limitations and potential value of its own computation.

We can express the opportunity as an expected value of computation:

\\[ \operatorname{VOC}(a\mid s)= \mathbb E[V_R(m_a)-V_R(m_0)\mid s] \\]

and its computational efficiency as:

\\[ \eta(a\mid s)= \frac{\operatorname{VOC}(a\mid s)} {\mathbb E[C(a)\mid s]} \\]

where \\(C(a)\\) is the computational cost of the proposed correction.

We should not optimize this ratio in isolation: the absolute gain, downside risk, total detection cost and remaining resource constraints also matter.

A more complete intelligence policy chooses when to search, what to search, what evidence to trust, when to reconsider and when to abstain.

### **Primordia — Selective Computational Intelligence**

Conceptual research architecture. Its value depends on independent experimental confirmation.

The ultimate objective is not unrestricted recursive learning or additional computational complexity. It is a system capable of allocating finite computational resources according to expected decision value.

That is a much stronger formulation of predictive intelligence than our original history-reinforcement hypothesis.

# **50. Final research specification**

| Research parameter                 | Final proposed design             |
| ---------------------------------- | --------------------------------- |
| Program                            | Computational Failure Archaeology |
| Abbreviation                       | CFA                               |
| Primary objective                  | Decision quality per CPU cycle    |
| Initial calibration                | H4B5-060-18                       |
| Native discovery population        | Nine OTA CORE roots               |
| Successful comparison population   | Twelve independent families       |
| Minimum recurring causal mechanism | Three independent families        |
| Initial nominal search ceiling     | 7M nodes                          |
| Automatic architecture expansion   | Prohibited                        |
| Predictor development              | Conditional on causal evidence    |
| Primary validation budget          | 100K nodes                        |
| Mobile target                      | 200 ms                            |
| Intervention allowance             | One per root initially            |
| Existing H4B5 holdout              | Sealed                            |
| Tournament development             | Deferred                          |
| GitHub modifications               | None at this design stage         |

The proposed sample sizes, cost ceilings, C4 causal requirement and predictor-screening thresholds are design decisions I have introduced for your consideration. They are not empirical findings or previously approved protocol requirements.

I have studied your complete supplied plan, but I have not reopened the nine OTA CORE records or performed the detailed H4B5 regression autopsy in this turn. The actual dominant computational deficiency therefore remains unknown.

## **My priority**

I would resist building the entire CFA architecture immediately.

First, reconstruct one regression exceptionally well. Then investigate nine native search failures and comparable successful searches. Only after discovering a recurring causal mechanism should we design its predictor.

The first breakthrough we are looking for is the ability to make this statement with evidence:

> Stockfish had sufficient computational resources to discover a better decision. We have identified where those resources were spent, why the better move was overlooked, how to recover it within the same budget, and which information available at the time could have predicted the need for that correction.

If we can accomplish that across independent position families, we will have given predictive intelligence a concrete, measurable purpose inside LOBE.

**Discover the weakness. Establish causality. Predict the opportunity. Correct economically. Validate independently.**

☕⛏️🔬🧠♟️♾️❤️
