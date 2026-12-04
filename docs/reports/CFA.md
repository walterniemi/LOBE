# **LOBE — Computational Failure Archaeology**

*Research Directorate · CFA-I · December 3, 2026*

## **Program status**

CFA-I

Laboratory target

# **100K**

Nodes per position

Mobile target

# **200 ms**

End-to-end decision deadline

New searches authorized

# **0**

Architectural expansion

## **Frozen**

**Current mission:** H4B5 scientific closure and reconstruction of the computational regression in `h4b-060-18`.

## **1. Governing research specification**

I have read the complete 1,439-line [CFA specification](https://github.com/walterniemi/LOBE/blob/main/docs/reports/spec.md?utm_source=chatgpt.com), including all 16 parts and 50 numbered sections. The canonical document is presently stored as `spec.md`, rather than `CFA spec.md`.

Verified specification blob:

`49dc3e7eaa9ae0ca32f621b56b52812cfab7883c`

The central methodological distinction between S019 and CFA is important: **we must demonstrate that a consequential computational deficiency exists before engineering a mechanism to correct it.**

The research objective is not more sophisticated search machinery. It is superior resource allocation, measurable through independently graded decisions under equivalent computational constraints.

\\[ \Delta V(s,a;B)=V_R(m_a)-V_R(m_0) \\]

\\[ U(s_t,a)= \mathbb E[\Delta V\mid s_t,a] -\lambda\mathbb E[\Delta T\mid s_t,a] -\rho\mathbb E[(-\Delta V)\_+\mid s_t,a] \\]

Decision gain, computational expenditure and downside risk will initially be reported separately. We will not invent penalty weights or optimize them retrospectively to improve an experimental result.

## **2. H4B5 — Scientific closure**

I located the existing [CFA-I director's decision record](https://github.com/walterniemi/LOBE/blob/research/cfa-director/Stockfish2LOBE/evidence/CFA-I-director-record.md?utm_source=chatgpt.com), and reconciled its reported results with the [H4B5 preregistered criteria](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/evidence/S019-H4B5-preregistered-criteria.json?utm_source=chatgpt.com) and the complete [S019 specification](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/experiments/S019-SCR/SPEC.md?utm_source=chatgpt.com).

Scientific verdict: failed advancement

Qualified mean decision gain

# **−1.125 cp**

Required: ≥ +2 cp

Risk-adjusted mean

# **−4.25 cp**

Required: ≥ +2 cp

Material improvement families

# **0 / 48**

Required: ≥ 3

Advantage over RANDOM

# **−0.417 cp**

Required: ≥ +1 cp

Preregistered thresholds versus archived results, centipawns

Observed

Required

| Acceptance criterion         | Required | Result    | Verdict |
| ---------------------------- | -------- | --------- | ------- |
| Qualified gain               | ≥ +2 cp  | −1.125 cp | Fail    |
| Risk-adjusted gain           | ≥ +2 cp  | −4.25 cp  | Fail    |
| Improvement families         | ≥ 3      | 0         | Fail    |
| Material regressions         | ≤ 1      | 1         | Pass    |
| Major regressions            | 0        | 0         | Pass    |
| Improvement/regression ratio | ≥ 2:1    | 0:1       | Fail    |
| Advantage over RANDOM        | ≥ +1 cp  | −0.417 cp | Fail    |
| Material direct wins         | ≥ 2      | 0         | Fail    |

**Director's disposition:** Archive GAP–C100 as a negative policy result. Do not tune its thresholds, switch the primary selector retrospectively, or consume the original validation population in an attempt to rescue it.

### **What S019 established—and what it did not**

| Investigation | Established result                                                                               |
| ------------- | ------------------------------------------------------------------------------------------------ |
| S019-I        | Native reduced-search behavior is observable with validated telemetry.                           |
| S019-III      | Same-depth replay can alter final decisions even with zero additional descendant nodes.          |
| S019-H        | History mutations were implicated in all nine changed decisions within the frozen replay cohort. |
| S019-H1/H2    | Direct history transactions reproduced the historical trajectories across the 61 cases.          |
| S019-H2B/H3   | Intervention strength exhibited nonmonotonic behavior.                                           |
| H4A1/H4A2     | Certified history transformations could be reconstructed from live search state.                 |
| H4B           | Independent pilot produced limited decision changes.                                             |
| H4B5          | The frozen selector failed to demonstrate sufficient independent utility.                        |

S019's substantial engineering achievements remain valid within their documented experimental scope. The negative H4B5 result does not invalidate them.

However, **controllability is not predictive intelligence.** Being able to alter a search trajectory does not establish that we know when altering it will be beneficial.

## **3. CFA-I — Computational regression autopsy**

### **Calibration case: h4b-060-18**

TWIC1673 · Game 5676 · Ply 60 · White to move

Native OFF

# **a3a4**

GAP–C100

# **e1e6**

# **−54 cp**

Qualified D30 decision regression

-72 cp-66 cp-60 cp-54 cp-48 cpD26D28D30

Referee gap drift: 15 cp. Within the frozen convergence tolerance.

The director's archived autopsy establishes the following event sequence.

**01 — Native parity**

OFF, DISCOVERY and mask-zero OBS produced identical normalized UCI outputs and final node counts.

**02 — Certified intervention**

Event e0001, iteration 12, aspiration attempt 16, candidate rank 8, move f2f3. Nominal child depth 11; reduced depth 10. Returned score equalled alpha.

**03 — Continuation history mutation**

One certified entry was changed from 3579 to 4009. Requested bonus: 488. Immediate node count remained 7,268.

**04 — First consequential consumption**

Unresolved. The first search decision affected by the modified entry has not been established.

**05 — Computational displacement**

Unresolved. Candidate-specific node redistribution, reduction and pruning consequences require further evidence.

**06 — First visible root-choice divergence**

Last common reported checkpoint: D14 at 39,718 nodes. At D15, OFF retained a3a4 while C100 reported e1e6.

**07 — Final decision damage**

The archived referee result qualifies the intervention as a material regression of −54 cp.

### **Director's causal assessment**

We know what was modified and what the final consequence was. We do not yet know precisely how the modified history entry redirected the search.

The crucial missing evidence lies between nodes 7,268 and the first visible D15 divergence. An earlier internal divergence could exist despite identical reported root PVs.

The candidate mechanism is **CFA-F08: memory interference**, potentially manifesting through F01 ordering, F02 reduction, F03 pruning or F05 resource misallocation. These classifications remain hypotheses.

This calibration is an intervention-induced regression, not an independently reproduced native Stockfish deficiency. It contributes **zero qualifying families** toward the future C4 causal-recovery gate.

## **4. Research team assignments**

The following work orders are restricted to offline analysis, source inspection and evidence verification. No new native execution is authorized.

### **Computational Archaeologist**

CFA-I-001 · Computational reconstruction

Authorized — offline

Recover and align the archived OFF, OBS and C100 traces. Reconstruct the candidate lifecycle for f2f3, a3a4 and e1e6. Identify the earliest observable consequential divergence and explicitly document missing links.\
**Deliverable:** Annotated regression autopsy with evidence references, event identities and competing explanations.

### **Native Engine Engineer**

CFA-I-002 · Static source investigation

Authorized — read only

Map the certified continuation-history coordinate to its possible native consumers using the pinned H4B5 source. Identify ordering, reduction, pruning and overwrite pathways. Propose the smallest passive diagnostic watch capable of resolving the missing causal link.\
**Deliverable:** Source-level dependency map and instrumentation proposal. No implementation yet.

### **Independent Auditor**

CFA-I-003 · Scientific integrity

Authorized — offline

Reconcile the preregistered thresholds, denominators, unresolved penalties, selector overlap, grading completeness, archive identities and population isolation. Independently verify the calibration evidence where raw records are available.\
**Deliverable:** PASS, FAIL or UNRESOLVED disposition for every scientific acceptance criterion.

### **Research Director**

CFA-I-004 · Scientific governance

Maintain the master decision record, resolve conflicting interpretations, control integration and determine whether additional evidence justifies a narrowly bounded replay.\
**Deliverable:** CFA-I gate disposition and, only if necessary, a computational authorization request to the PI.

These assignments are issued here as work orders. They have not been dispatched to separate running agents.

## **5. Branch ownership and interface contracts**

I found an existing director branch. There is no reason to create a competing governance branch.

| Branch                      | Responsibility                                       |
| --------------------------- | ---------------------------------------------------- |
| `main`                      | Canonical CFA specification                          |
| `research/cfa-director`     | Director's decision record and scientific governance |
| `Stockfish2LOBE`            | Experimental native engine lineage                   |
| `research/ota-stage2`       | Historical OTA evidence and review protocol          |
| `research/sani-arena`       | Existing Arena integration infrastructure            |
| `research/evidence-archive` | Historical evidence custody                          |

Future engineering branches must originate from explicitly approved source commits. They must not silently inherit unrelated experimental modifications.

### **Shared evidence contract**

Every investigation must preserve the following information:

### **CFA evidence record — proposed logical contract**

| Identity               | Case ID, family ID, population                                       |
| ---------------------- | -------------------------------------------------------------------- |
| Provenance             | Archive SHA-256, source commit, binary and NNUE hashes               |
| Search configuration   | Full move history, budget, engine options                            |
| Event                  | Iteration, attempt, position key, move, ply, nodes, state transition |
| Observation            | Raw evidence location, values, units, bounds                         |
| Interpretation         | Hypothesis, competing explanations, causal confidence                |
| Independent assessment | Referee identity, checkpoints, qualification, audit status           |

This is a coordination contract, not authorization to create a new software subsystem. Existing parsers and evidence formats should be reused wherever possible.

## **6. Population protection**

### **Original H4B population — 120 families**

24

48

24

24

H4B pilot

Historical development

\
**24**

H4B5 development

Historical development

\
**48**

Validation

Sealed

\
**24**

Holdout

Sealed

\
**24**

The original validation and holdout populations remain sealed. The 72 previously investigated development families cannot provide independent confirmation for hypotheses subsequently derived from them.

The future CFA populations remain separate.

| Population                    | Families | Status                |
| ----------------------------- | -------- | --------------------- |
| CFA-I calibration             | 1        | Historical            |
| OTA CORE discovery            | 9        | Pending qualification |
| Successful-search controls    | 12       | Pending selection     |
| Additional Arena discovery    | Up to 12 | Conditional           |
| Predictor development         | 24       | Future reservation    |
| Independent 100K validation   | 48       | Future reservation    |
| Independent 200 ms validation | 48       | Future reservation    |

### **OTA and Arena findings**

I reviewed the [OTA Stage 2A protocol](https://github.com/walterniemi/LOBE/blob/research/ota-stage2/research/engine/ota/README.md?utm_source=chatgpt.com), [SANI Arena integration](https://github.com/walterniemi/LOBE/blob/research/sani-arena/research/engine/SANI_ARENA.md?utm_source=chatgpt.com), [Generation II experimental pipeline](https://github.com/walterniemi/LOBE/blob/research/sani-arena/engines/quantum/generation2/README.md?utm_source=chatgpt.com) and [historical referee methodology](https://github.com/walterniemi/LOBE/blob/main/research/engine/forensics/F004-deep-referee.md?utm_source=chatgpt.com).

OTA Stage 2A describes eight historical games, 1,200 positions and nine CORE roots with 21 candidate moves.

Its isolated-FEN D30 analysis is discovery evidence, not a controlled full-history counterfactual. Consequently, historical OTA and Arena losses must not automatically be classified as native Stockfish deficiencies.

Each CORE root must pass its own reproduction and referee-qualification gate.

## **7. Master scientific progression**

00 — CFA-I calibration

Regression reconstruction and methodological validation

Active

01 — Native failure

Reproduced material and stable decision loss

02 — Recurrence

Common mechanism across ≥ 3 independent families

03 — Causality

Qualified equal-budget recovery in ≥ 3 families

04 — Predictability

Pre-decision discrimination against matched RANDOM

05 — Generalization

Independent 48-family, 100K validation

06 — Computational economics

Independent ARM64, 200 ms validation

07 — Competitive confirmation

Separately authorized paired tournament

The progression is conditional, not chronological by default. A failed gate can terminate a research direction permanently.

The eventual production economics targets remain:

| Metric                                    | Target |
| ----------------------------------------- | ------ |
| Median matched-node runtime overhead      | ≤ 3%   |
| P95 runtime overhead                      | ≤ 10%  |
| Dynamic allocations in predictor hot path | 0      |
| External inference dependencies           | 0      |
| Unbounded correction loops                | 0      |
| Interventions per root                    | ≤ 1    |
| Mobile decision deadline                  | 200 ms |

Fixed-node improvements alone cannot authorize deployment.

## **8. Computational expenditure ledger**

The ceilings below come from the canonical specification. They are not standing authorizations.

Initial program ceiling

# **7.0M**

Nominal search nodes

Nodes spent this session

# **0**

No engine execution

CFA-I calibration

4 searches · 0.4M

OTA CORE observation

18 searches · 1.8M

Successful controls

24 searches · 2.4M

Causal counterfactuals

24 searches · 2.4M

Total proposed ceiling

**70 searches**



Excludes deep referee grading, historical-budget reproduction, compilation and correctness benchmarks. Those expenses require separate accounting and approval.

## **9. CFA-I acceptance checklist**

### **Calibration work register**

3/6

Record H4B5 verdict against preregistration

Recover and independently verify original OFF/GAP archives

Establish precise intervention identity and reported referee preference

Identify first consequential internal divergence

Reconstruct candidate allocation and decisive chess continuation

Document competing explanations and missing evidence

Current checklist reflects the existing director record and documentation reviewed. Interactive changes do not modify the repository or constitute independent verification.

## **10. Immediate research decision**

**H4B5 policy investigation: CLOSED — negative result.**

**CFA-I calibration: ACTIVE — archive-based reconstruction with unresolved internal causality.**

**CFA-II architectural progression: NOT YET AUTHORIZED.**

The main blocker is the absence of the original raw H4B5 result and referee archives in my accessible evidence during this review. I could inspect their documented hashes, reported outcomes and the previous director's autopsy, but I could not independently reconstruct the raw computational events or referee PVs. The individual nine OTA CORE records also remain to be recovered.

I have made no repository modifications, launched no searches and consumed no validation or holdout positions. The work assignments, evidence contract and current progression hold are my governance decisions under your mandate.

The next priority is to recover the original H4B5 evidence and exhaust its diagnostic value offline. If that cannot establish the first consequential consumption of the modified history entry, the engineer must submit a case-local instrumentation proposal within the four-search CFA-I ceiling for PI approval.

**Our first achievement in CFA should be a scientifically defensible explanation of a computational failure—not another engine feature.**
