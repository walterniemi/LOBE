# **CFA-I-003 — Independent Scientific Audit and Gate Recommendation**

**LOBE — Computational Failure Archaeology**

| Audit parameter      | Record                                                                            |
| -------------------- | --------------------------------------------------------------------------------- |
| Appointment          | Independent Scientific Auditor                                                    |
| Reporting authority  | Research Director and Principal Investigator                                      |
| Repository           | walterniemi/LOBE                                                                  |
| Work order           | CFA-I-003                                                                         |
| Audit date           | December 3, 2026                                                                  |
| Experimental lineage | Stockfish2LOBE                                                                    |
| Director branch      | research/cfa-director                                                             |
| Calibration case     | h4b-060-18                                                                        |
| Audit scope          | Scientific verification, provenance, experimental integrity and progression gates |

## **1. Executive verdict**

**H4B5 — Primary policy acceptance**

Reported results fail the frozen GAP–C100 acceptance criteria.

FAIL

**H4B5 — Independent experimental integrity**

Protocol recovered; original experimental evidence not yet independently authenticated.

UNRESOLVED

**CFA-I — Calibration completeness**

Reported regression is arithmetically consistent, but raw causal and referee evidence is required.

UNRESOLVED

**CFA-II — Scientific progression**

Evidence acquisition may continue; experimental progression requires a separate gate decision.

CONDITIONAL

**Native architecture modification**

No independently established causal recovery or predictive utility.

NOT AUTHORIZED

### **1.1 Principal scientific finding**

The conclusion that the preregistered GAP–C100 policy should **not advance into confirmatory validation** is consistent with the original acceptance criteria and the reported H4B5 outcomes.

However, three propositions must remain separate:

- The reported experiment failed its acceptance criteria.
- The experiment was conducted with complete scientific integrity.
- The mechanism responsible for the calibration regression has been established.

The first is supported by the recovered protocol and reported numerical outcomes. The second and third require substantially stronger underlying evidence.

A policy can be rejected without establishing the precise mechanism through which it failed. Conversely, documenting a negative result does not automatically establish complete chain of custody or causal understanding.

### **1.2 Evidence classification**

Throughout this audit, I distinguish four evidence levels.

| Level | Evidence classification                  | Meaning                                                                                     |
| ----- | ---------------------------------------- | ------------------------------------------------------------------------------------------- |
| E1    | Independently inspected primary evidence | Original source, raw logs, archive contents or immutable protocol inspected directly        |
| E2    | Independently derived result             | Calculation or logical deduction from identified inputs                                     |
| E3    | Historical reported evidence             | Claim documented by the research team but not independently reconstructed from raw evidence |
| E4    | Mechanistic hypothesis                   | Plausible explanation requiring further verification                                        |

An E2 calculation based on E3 inputs does not elevate those inputs to E1.

This distinction is particularly important for the reported −54 cp calibration regression.

## **2. Source and archive verification**

### **2.1 Repository identity**

I accessed the repository directly and recovered the following source identities.

| Repository object                                       | Verified Git identity                      |
| ------------------------------------------------------- | ------------------------------------------ |
| Current main branch HEAD                                | `0e1f8dedfb100c9bf41e56f76939287f6969aa3e` |
| Canonical specification revision referenced by Director | `d4ff8ff3acd902837a315f25d81b5b5842847e24` |
| Canonical spec.md blob                                  | `49dc3e7eaa9ae0ca32f621b56b52812cfab7883c` |
| Experimental runner commit                              | `153b4f05fc3c49d34a55e558fe216901e452010f` |
| Director branch HEAD                                    | `be68805d5f745ac05e9cc5c934396c1c117b01e6` |
| Pinned native source                                    | `922bbe7f71765180e4d1271345c9311cb4dc7bcf` |

**Specification identity: PASS.**

The `spec.md` blob retrieved from main matches the specification revision cited in the Director's record. The different branch HEAD does not, in this instance, indicate a change to the canonical specification.

The original native source commit is accessible. The H4B5 runner commit explicitly identifies its purpose as freezing independent utility criteria and the matched C100 experiment.

### **2.2 Primary documents inspected**

| Document                                                                                                                                                                                        | Audit purpose                                        |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| [Canonical CFA specification](https://github.com/walterniemi/LOBE/blob/d4ff8ff3acd902837a315f25d81b5b5842847e24/spec.md?utm_source=chatgpt.com)                                                 | CFA methodology and advancement gates                |
| [S019 historical specification](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/SPEC.md?utm_source=chatgpt.com)           | Experimental lineage                                 |
| [H4B5 preregistration](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/evidence/S019-H4B5-preregistered-criteria.json?utm_source=chatgpt.com)  | Frozen numerical criteria                            |
| [H4B pilot protocol](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/RUN_H4B.md?utm_source=chatgpt.com)                   | Population and pilot controls                        |
| [H4B5 execution protocol](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/RUN_H4B5.md?utm_source=chatgpt.com)             | Search and grading configuration                     |
| [H4B5 evaluator](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/evaluate_h4b5.py?utm_source=chatgpt.com)                 | Outcome arithmetic                                   |
| [H4B5 audit implementation](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/audit_h4b5.py?utm_source=chatgpt.com)         | Evidence integrity checks                            |
| [Corpus builder](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/build_h4b_corpus.py?utm_source=chatgpt.com)              | Family construction and partitioning                 |
| [H4B5 referee implementation](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/run_h4b5_referee.py?utm_source=chatgpt.com) | Independent successor grading                        |
| [F004 referee methodology](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/research/engine/forensics/F004-deep-referee.md?utm_source=chatgpt.com)             | Historical grading differences                       |
| [OTA Stage 2A protocol](https://github.com/walterniemi/LOBE/blob/4b97b3fd445ede8716b7d9308fb837a276f862ca/research/engine/ota/README.md?utm_source=chatgpt.com)                                 | Native failure discovery limitations                 |
| [Arena integration](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/research/engine/SANI_ARENA.md?utm_source=chatgpt.com)                                     | Tournament and review methodology                    |
| [Director's decision record](https://github.com/walterniemi/LOBE/blob/be68805d5f745ac05e9cc5c934396c1c117b01e6/Stockfish2LOBE/evidence/CFA-I-director-record.md?utm_source=chatgpt.com)         | Historical claims requiring independent verification |

The three source blobs frozen in the H4B5 preregistration include:

| Component          | Git blob SHA                               | Finding                                                       |
| ------------------ | ------------------------------------------ | ------------------------------------------------------------- |
| `h4b5_protocol.py` | `874cecc357c5b2cbf7f43c88bed87dfa7af7cdcb` | Matches recovered source                                      |
| `evaluate_h4b5.py` | `acaa99726b8bfe9773ec09db256e394e622a9fee` | Matches recovered source                                      |
| `test_h4b5.py`     | `da8ac5cf45c228924aa5c382eab985b09e427ecf` | Recorded in preregistration; tests not independently executed |

There is no demonstrated discrepancy between the inspected evaluator and its preregistered identity.

### **2.3 Archive chain of custody**

The most important limitation of this audit is the absence of the original H4B5 experimental archives from the accessible evidence set.

I inspected the mounted project archives, searched accessible project and Library records, examined relevant repository trees, and checked repository releases and Actions artifacts.

The accessible ZIP archives concern OTA, Arena, Forge, Flow, Magnitude, Relay and M448 research. They do not contain the original H4B5 results.

| Evidence object                   | Expected SHA-256, abbreviated | Verification                                           |
| --------------------------------- | ----------------------------- | ------------------------------------------------------ |
| Original H4B pilot archive        | `4085e43c…ae1b9`              | Frozen digest recovered; archive unavailable           |
| H4B pilot referee archive         | `f848f0c8…d67387`             | Frozen digest recovered; archive unavailable           |
| Frozen corpus manifest            | `e961b15a…d33575`             | Frozen digest recovered; manifest bytes unavailable    |
| H4A2 results archive              | `20bc7054…8bf88`              | Frozen digest recovered; archive unavailable           |
| H4B5 results archive              | `a1fb451a…9ba9d5`             | Director's reported digest only                        |
| H4B5 search executable            | `094ce76a…e7a179`             | Director's reported digest only                        |
| NNUE network                      | `1a298aa5…e52dfc2`            | Expected digest verified in source; binary unavailable |
| Original S019-F reference archive | `da9fa4db…e6ff82`             | Frozen digest recovered; archive unavailable           |
| Blinded H4B5 grading queue        | `9ae36f10…2b6676`             | Director's reported digest only                        |
| H4B5 referee results archive      | Not independently recovered   | Unavailable                                            |
| H4B5 evaluator output             | `h4b5-evaluation-v1`          | Schema verified; original report.json unavailable      |

An expected SHA-256 is not equivalent to computing SHA-256 over an original artifact.

Accordingly, I cannot independently certify H4B5 archive completeness, executed binary identity, grading completeness or actual experimental configuration.

### **2.4 Referee binary discrepancy**

The original S019-F referee and the H4B pilot referee are demonstrably different pinned references.

**S019-F original referee**

8f46363832337499757de9a64d0d1c74ccab7dd0a97680a1c896ba74637c6854

**H4B pilot referee**

e0bf17f42d1cba23c17b514c27dff36bc5303174e149facf1774d769828ee63a

**H4B5 referee — reported**

e0bf17f42d1cba23c17b514c27dff36bc5303174e149facf1774d769828ee63a

**OTA Stage 2A referee — recorded in inspected archive**

b03afe6164ef319259cd546969c74d72a012e4b2fd66bb6d3edf55731c8db718

The H4B5 protocol explicitly permitted either the original S019-F binary or the newer pilot binary, provided one reference was selected for the entire experiment.

Therefore:

- The reported use of the pilot referee in H4B5 is not itself a protocol violation.
- Sharing the same NNUE does not establish executable equivalence.
- The binary difference has not been explained at the build or source level.
- OTA scores cannot be substituted for missing H4B5 successor grades.

There is an additional methodological difference: F004's historical forced-move grading and provisional convergence rule are not identical to H4B5's full-history successor grading and maximum gap-range rule.

**Referee compatibility rule: PASS at protocol level. Actual H4B5 compliance: UNRESOLVED.**

### **2.5 Experimental configuration**

| Parameter                        | Frozen requirement        |
| -------------------------------- | ------------------------- |
| Primary selector                 | GAP                       |
| Action                           | C100                      |
| Intervention mask                | 4 — continuation history  |
| Strength                         | 100%                      |
| Nominal root budget              | 100,000 nodes             |
| Threads                          | 1                         |
| Hash                             | 32 MiB                    |
| Independent development families | 48                        |
| Independent search ceiling       | 384 searches              |
| Historical regression checks     | 12 additional searches    |
| Maximum active interventions     | 1 per search              |
| GAP eligibility margin           | 0–32 internal score units |
| RANDOM seed                      | 19085                     |
| Bootstrap seed                   | 19086                     |
| Corpus selection seed            | 19081                     |
| Referee checkpoints              | D26, D28, D30             |
| Referee hash                     | 512 MiB                   |
| Referee MultiPV                  | 1                         |
| Tablebase probing                | Disabled                  |
| Maximum referee gap range        | 15 cp                     |

These are independently recovered requirements, not independently verified execution results.

## **3. Independent acceptance-criteria calculations**

### **3.1 Frozen acceptance gates**

The original H4B5 preregistration establishes eight substantive decision-utility and selector criteria.

Using the original evaluator implementation, the required decision is:

\\[ \text{Advance GAP} = \text{UtilityPass}\land\text{SelectionPass} \\]

Grading completeness and experimental integrity are prerequisites to a valid advancement decision.

The threshold values have not been altered in this audit.

### **3.2 Reconstructing the available arithmetic**

The Director's record reports the following GAP outcomes:

| Reported quantity               | Count |
| ------------------------------- | ----- |
| Development families            | 48    |
| GAP interventions               | 32    |
| Changed final decisions         | 5     |
| Unchanged final decisions       | 43    |
| Unresolved changed decisions    | 2     |
| Qualified changed decisions     | 3     |
| Qualified material regressions  | 1     |
| Qualified material improvements | 0     |

From these reported counts, the family distribution is:

## **48 development families**

Unchanged

**43**

89.6%

Qualified nonmaterial changes

**2**

4.2%

Qualified material regression

**1**

2.1%

Unresolved changes

**2**

4.2%

Reconstructed from the reported aggregate counts, not independently enumerated from raw family records.

The individual scores of the two remaining qualified changed decisions are unavailable. I do not assume that each was exactly zero.

### **3.3 Qualified gain divided by all 48 families**

The frozen evaluator calculates:

\\[ \mu_Q=\frac{\sum\_{i\in Q}\Delta_i}{48} \\]

The reported −1.125 cp implies:

\\[ \sum\_{i\in Q}\Delta_i =48(-1.125)=-54\text{ cp} \\]

If h4b-060-18 contributes −54 cp, the other qualified outcomes must collectively sum to zero.

That is internally consistent with the reported outcome counts. However, without the family-level grade records, the numerator remains reconstructed from the reported mean rather than independently summed from original observations.

\\[ \boxed{\mu_Q=-1.125\text{ cp}} \\]

**Conditional acceptance verdict: FAIL.**

Required: at least +2 cp.

A terminology correction is warranted. The evaluator separately calculates the mean among qualified families. With 46 qualified outcomes, that quantity would be:

\\[ \frac{-54}{46}\approx-1.174\text{ cp} \\]

The frozen gate uses **−1.125 cp over all 48**, not −1.174 cp over the qualified subset.

### **3.4 Risk-adjusted mean**

The original evaluator implements:

\\[ R_i= \begin{cases} \Delta_i,&\text{qualified}\\\ -75,&\text{unresolved} \end{cases} \\]

With two reported unresolved outcomes:

\\[ \sum R_i=-54+2(-75)=-204 \\]

Therefore:

\\[ \boxed{\mu_R=\frac{-204}{48}=-4.25\text{ cp}} \\]

This exactly reproduces the reported risk-adjusted mean using the reported qualified total and unresolved count.

**Conditional acceptance verdict: FAIL.**

### **Risk-adjusted mean decomposition**

Qualified contribution per family

# **−1.125 cp**

Unresolved risk charge per family

# **−3.125 cp**

Combined risk-adjusted mean

# **−4.25 cp**

Frozen acceptance threshold: +2 cp

The −150 cp aggregate penalty is an accounting charge. It is not an observed loss in chess evaluation.

The risk-adjusted mean must not be reported as the engine's measured mean deterioration.

### **3.5 Improvement and regression counts**

Using the original frozen classifications:

| Qualified D30 gap                 | Classification         |
| --------------------------------- | ---------------------- |
| ≥ +75 cp                          | Major improvement      |
| +25 to +74 cp                     | Material improvement   |
| −24 to +24 cp                     | No material difference |
| −25 to −74 cp                     | Material regression    |
| ≤ −75 cp                          | Major regression       |
| Missing or unstable qualification | Unresolved             |

The reported −54 cp calibration case belongs to the material regression category, provided the referee comparison qualifies.

The two unresolved families must not be counted as observed major regressions simply because their assigned risk charge is −75 cp.

The reported counts are internally consistent:

\\[ I=0,\qquad R=1,\qquad R\_{\mathrm{major}}=0 \\]

\\[ \frac{I}{R}=\frac{0}{1}=0 \\]

The ratio criterion fails the frozen 2:1 requirement.

These counts cannot be independently enumerated without the original evaluator outcomes and referee task records.

### **3.6 GAP advantage over RANDOM**

The frozen implementation compares the two family-level risk scores:

\\[ A\_{G,R}=\frac{1}{48} \sum\_{i=1}^{48}(R\_{G,i}-R\_{R,i}) \\]

The reported distinct matched subgroup contains 16 families with an average advantage of −1.25 cp.

Its implied aggregate difference is:

\\[ 16(-1.25)=-20\text{ cp} \\]

If the other 32 families contribute zero net difference, the all-family result is:

\\[ \frac{-20}{48} =-0.416666\ldots\text{ cp} \\]

This rounds to the reported −0.417 cp.

The result is arithmetically consistent, but the assumption about the other 32 families cannot be independently verified.

**Conditional acceptance verdict: FAIL.**

The direct material-win count of zero likewise remains a reported outcome rather than an independently enumerated finding.

### **3.7 Acceptance matrix**

| Frozen criterion                 | Requirement | Reported/reconstructed | Conditional verdict |
| -------------------------------- | ----------- | ---------------------- | ------------------- |
| Qualified gain over all families | ≥ +2 cp     | −1.125 cp              | FAIL                |
| Risk-adjusted mean               | ≥ +2 cp     | −4.25 cp               | FAIL                |
| Qualified improvement families   | ≥ 3         | 0                      | FAIL                |
| Material regression families     | ≤ 1         | 1                      | PASS                |
| Major regression families        | 0           | 0                      | PASS                |
| Improvement/regression ratio     | ≥ 2         | 0                      | FAIL                |
| GAP advantage over RANDOM        | ≥ +1 cp     | −0.417 cp              | FAIL                |
| Material direct paired wins      | ≥ 2         | 0                      | FAIL                |
| Complete grading                 | 100%        | Reported complete      | UNRESOLVED          |

Reported gates failed

# **6**

Reported gates passed

# **2**

Original policy gates

# **8**

Conditional on the reported outcomes being authentic and complete.

### **3.8 Is unresolved-outcome accounting responsible for the failure?**

No.

Even if the unresolved risk penalty were hypothetically removed, without changing the frozen evaluation, the qualified gain remains −1.125 cp.

The minimum improvement count also fails independently of the risk penalty.

The observed policy rejection therefore cannot be explained solely by the conservative −75 cp convention.

That does not establish that GAP has negative expected utility in every future population. It establishes that the reported experiment did not meet its own prespecified advancement standard.

## **4. Population integrity audit**

### **4.1 Original frozen partition**

The recovered corpus builder establishes a 120-family population, stratified across four game plies: 40, 41, 60 and 61.

### **Original H4B population — 120 families**

# **24**

# **48**

# **24**

# **24**

H4B pilot

**24 families**

H4B5 development

**48 families**

Sealed validation

**24 families**

Sealed holdout

**24 families**

Frozen design verified in repository source. Actual partition membership remains unauthenticated.

The pilot is a predetermined subset of the original 72-family development partition. It is not an additional 24 families outside the 120.

| Stratum   | Pilot  | H4B5 development | Validation | Holdout |
| --------- | ------ | ---------------- | ---------- | ------- |
| Ply 40    | 6      | 12               | 6          | 6       |
| Ply 41    | 6      | 12               | 6          | 6       |
| Ply 60    | 6      | 12               | 6          | 6       |
| Ply 61    | 6      | 12               | 6          | 6       |
| **Total** | **24** | **48**           | **24**     | **24**  |

The source enforces unique game identities, unique family anchors, nonoverlapping sampled board paths from ply 16 onward, deterministic selection and exclusion of supplied historical positions.

These are meaningful safeguards against direct contamination.

However, the corpus builder itself appropriately acknowledges that path-disjointness does not prove statistical independence. Shared opening structures, tactical motifs and unknown prior exclusions remain possible dependencies.

### **4.2 Seal integrity**

| Question                                                | Protocol finding                   | Actual evidence finding |
| ------------------------------------------------------- | ---------------------------------- | ----------------------- |
| Validation excluded from search                         | Yes                                | UNRESOLVED              |
| Holdout excluded from search                            | Yes                                | UNRESOLVED              |
| Original corpus retained                                | Required by frozen manifest digest | UNRESOLVED              |
| Pilot excluded from H4B5 denominator                    | Enforced by loader                 | UNRESOLVED              |
| Outcome-driven resampling prohibited                    | Yes                                | UNRESOLVED              |
| Historical cases excluded from independent family count | Yes                                | UNRESOLVED              |

The Director's record reports zero validation and holdout searches. That is not a substitute for independent inspection of execution records.

I did not open sealed position contents.

An important implementation issue is that the existing `build_h4b_corpus.validate()` function reads and replays the validation and holdout JSONLs. Running the standard H4B5 audit would therefore exceed this work order's restrictions.

For independent verification, the custodian should supply a metadata-only certificate containing partition counts, file digests, disjointness results and searched development identifiers.

### **4.3 Search-count reconciliation**

The Director reports:

| Experimental activity              | Reported count |
| ---------------------------------- | -------------- |
| Native observations                | 13,583         |
| Actionable opportunities           | 593            |
| Distinct C100 interventions        | 61             |
| Distinct changed interventions     | 11             |
| Distinct family/alternative pairs  | 10             |
| Independent root-search executions | 218            |

The original evaluator audits one OFF and one DISCOVERY search per development family, followed by an OBS and C100 pair for each distinct selected event.

Accordingly:

\\[ N\_{\mathrm{searches}} =2(48)+2(61) \\]

\\[ \boxed{N\_{\mathrm{searches}}=218} \\]

This independently reconstructs the reported search count.

The nominal expenditure is:

\\[ 218\times100{,}000 =21{,}800{,}000\text{ nodes} \\]

The canonical specification reports approximately 21.81 million actual independent search nodes. Actual node expenditure cannot be reconstructed without the raw counters.

The twelve historical regression searches and correctness benchmarks are separate from the independent development experiment.

Most importantly:

\\[ \boxed{n\_{\mathrm{independent\ families}}=48} \\]

Neither 218 searches, 61 interventions nor 593 eligible events constitutes 218, 61 or 593 statistically independent families.

### **4.4 Selector overlap and deduplication**

The inspected H4B5 source implements three selectors.

| Selector  | Frozen behavior                                                                                 |
| --------- | ----------------------------------------------------------------------------------------------- |
| GAP       | First actionable event with rejection margin ≤ 32                                               |
| MemoryGap | First such event with prior leadership support                                                  |
| RANDOM    | Deterministically selected eligible event, matched by source and 20% budget band where possible |

RANDOM may select the same event as GAP. MemoryGap may also overlap GAP.

The execution schedule deduplicates on:

`(family/root identifier, event ordinal, action arm)`

The referee queue separately deduplicates on:

`(root FEN, complete history, final FEN, candidate move)`

This prevents multiple selectors from generating duplicate physical intervention searches or duplicate successor-grading tasks.

One intervention may legitimately contribute to several selector-specific policy estimates. Those estimates remain correlated and must not be pooled as independent outcomes.

**Deduplication design: PASS. Actual selector mappings: UNRESOLVED.**

### **4.5 Untested opportunities**

### **Reported counterfactual coverage**

# **10.29%**

**61 tested**

Distinct selected events

**532 untested**

Unknown intervention utility

Conditional on the reported opportunity and intervention counts:

\\[ 593-61=532 \\]

At least those 532 untested opportunities cannot receive empirically justified negative utility labels.

The inspected evaluator correctly exports opportunity features and selector membership without inventing outcomes for unselected events.

**Untested-outcome handling: PASS at source level.**

This distinction will be essential if H4B5 data are reused for predictor development. An observed opportunity that was never corrected is not a failed correction.

## **5. Calibration evidence audit — h4b-060-18**

### **5.1 Original position**

The Director's record identifies the position as:

- Source: TWIC1673, game 5676.
- Ply: 60.
- Original mover: White.
- Reported family digest: `8a16006fb1a4546a5e94c2bfb1f1095ed9540fd9713902e5b733b2378353d2ac`.

Reported root FEN:

4r1k1/1b5p/p3p1p1/1p6/8/PB6/1bP2PPP/4R1K1 w - - 0 31

&#x20;Copy FEN

**OFF: a3a4**

**C100: e1e6**

Board reconstructed from the reported FEN. Arrows indicate reported decisions, not independently reproduced searches.

Both reported moves are legal in the supplied position. The rook move e1e6 captures the black pawn on e6.

The complete 60-ply move history was unavailable. Consequently, the original position provenance, repetition context and historical family identity cannot be independently authenticated.

A FEN alone is insufficient for reproducing the exact original search state.

### **5.2 Reported intervention identity**

The archived event is described by the Director as follows.

| Event field             | Reported value       |
| ----------------------- | -------------------- |
| Root identifier         | h4b-060-18           |
| Event ordinal           | e0001                |
| Selector                | GAP                  |
| Action                  | C100                 |
| Iteration               | 12                   |
| Aspiration attempt      | 16                   |
| Candidate ordering rank | 8                    |
| Candidate move          | f2f3                 |
| Nominal child depth     | 11                   |
| Reduced child depth     | 10                   |
| Returned score          | −1649 internal units |
| Alpha                   | −1649 internal units |
| Child start node        | 7,251                |
| Child end node          | 7,268                |
| TT certificate probes   | 2                    |
| Plan entries            | 4                    |
| Applied mutations       | 1                    |

The reported rejection margin is independently calculable:

\\[ g=\alpha-v \\]

\\[ g=-1649-(-1649)=0 \\]

This satisfies the frozen GAP margin requirement.

Nevertheless, qualification as the actual first eligible event additionally requires inspection of the original trial record, certificate status, complete plan and event sequence.

The −1649 value is an internal search score, not a verified UCI centipawn evaluation.

### **5.3 Native history-update arithmetic**

This is the strongest independently reproducible portion of the calibration reconstruction.

I inspected `history.h` directly at the pinned native source commit. The continuation-history bound is:

\\[ D=30{,}000 \\]

The native update operator implements:

\\[ h'=h+b_c- \operatorname{trunc}\left( \frac{h|b_c|}{D} \right) \\]

where:

\\[ b_c=\operatorname{clamp}(b,-D,D) \\]

Reported mutation:

| Field                    | Value  |
| ------------------------ | ------ |
| Mutation sequence        | 2      |
| Table                    | 3      |
| Context                  | 85     |
| Coordinate a             | 11     |
| Coordinate b             | 58     |
| Original value           | 3,579  |
| Requested bonus          | 488    |
| Strength                 | 100%   |
| Native bound             | 30,000 |
| Reported resulting value | 4,009  |

### **Native continuation-history arithmetic verifier**

Initialized with the reported h4b-060-18 transaction. Uses the inspected native integer formula.

Original history value

Requested bonus

\\[ 3579+(488)-\operatorname{trunc}\left(\frac{3579\times488}{30000}\right) \\]

Native damping term

## **58**

Resulting history entry

# **4,009**

Net change

## **+430**

Restore calibration inputs

The exact calculation is:

\\[ 3579\times488=1{,}746{,}552 \\]

\\[ \operatorname{trunc} \left(\frac{1{,}746{,}552}{30{,}000}\right)=58 \\]

\\[ \boxed{3579+488-58=4009} \\]

The recorded transformation is consistent with the native source.

**Arithmetic: PASS.**

**Proof that this exact cell was mutated in the original run: UNRESOLVED.**

The latter requires the original mutation journal.

### **5.4 OFF/OBS parity**

The original audit implementation requires exact agreement in normalized UCI traces, final moves and actual node counts between OFF and observation-only searches.

It also verifies original child provenance and requires matching reported search prefixes before intervention.

The Director reports successful parity among:

`OFF → DISCOVERY → event-matched OBS`

I could verify the existence and scientific intent of those checks in source, but could not independently compare the original logs.

Consequently, actual calibration parity remains **UNRESOLVED**.

This is not a finding that parity failed.

### **5.5 Immediate resource accounting**

Using reported event values:

\\[ N\_{\mathrm{child}}=7268-7251=17 \\]

At the intervention transaction:

\\[ \Delta N\_{\mathrm{immediate}}=7268-7268=0 \\]

The reported stop-check counter remains 96.

These quantities are consistent with a direct history mutation that does not initiate an additional recursive search.

However, the certificate reportedly required two TT probes and a reversible move operation. These consume computation even if the search node counter does not advance.

The following are distinct claims:

| Claim                                    | Finding                                            |
| ---------------------------------------- | -------------------------------------------------- |
| No immediate additional search nodes     | Reported                                           |
| No immediate stop-counter change         | Reported                                           |
| No additional recursive search           | Supported by protocol design; execution unverified |
| Zero CPU cost                            | Not established                                    |
| No downstream computational displacement | Not established                                    |

A zero-node mutation is not a zero-cost intervention.

### **5.6 Final actual node counts**

| Search | Reported final nodes | Nominal overshoot |
| ------ | -------------------- | ----------------- |
| OFF    | 100,120              | 120               |
| C100   | 100,100              | 100               |

The actual node difference is:

\\[ 100100-100120=-20 \\]

Relative to the nominal budget:

\\[ \frac{-20}{100000}\times100=-0.02\\% \\]

Thus, the reported C100 search used 20 fewer actual nodes than OFF.

This is consistent with two searches operating under the same nominal node cap with slightly different overshoot. It is not proof of exact actual-node equality or equal CPU expenditure.

### **5.7 Referee convergence**

The Director reports intervention-minus-native gaps of:

### **Reported referee regression trajectory**

-80 cp-60 cp-40 cp-20 cp0 cpD26D28D30

D30 gap

# **−54 cp**

Gap range

# **15 cp**

Tolerance

# **15 cp**

Historical reported gaps; original successor-referee UCI logs unavailable.

Independent convergence calculation:

\\[ \max(-69,-58,-54)=-54 \\]

\\[ \min(-69,-58,-54)=-69 \\]

\\[ \boxed{\text{Gap range}=15\text{ cp}} \\]

The original criterion is inclusive:

\\[ \text{Gap range}\leq15\text{ cp} \\]

The reported regression therefore passes the numerical convergence requirement exactly at the boundary.

It also satisfies:

\\[ -75<-54\leq-25 \\]

That classifies the result as a material regression rather than a major regression.

However, numerical convergence alone is insufficient. The original protocol also requires exact, non-mate, unbounded scores at all three checkpoints, the correct original-mover perspective and the correct full-history successor positions.

Those conditions cannot be independently established from a summary of the differences.

**Convergence arithmetic: PASS.**

**Independent referee qualification: UNRESOLVED.**

**Is the −54 cp regression supported by independently inspectable original referee evidence in this audit? No.**

It remains a historically reported regression with internally consistent arithmetic. This is an evidentiary limitation, not a refutation of the reported result.

### **5.8 Earliest divergence versus causal divergence**

The Director's record describes the following timeline.

### **Reported computational chronology**

1. **Node 7,251**

   Reduced child search begins for f2f3.
2. **Node 7,268**

   Child returns at alpha. C100 reportedly modifies one continuation-history cell.
3. **Unknown internal event**

   First consumption, overwrite or consequential search decision involving the modified history cell has not been established.
4. **D14 — node 39,718**

   Last reported common root checkpoint: a3a4 at −563 cp.
5. **D15 — visible root-choice divergence**

   OFF

   **a3a4**

   81,599 reported nodes

   C100

   **e1e6**

   100,100 reported nodes
6. **Final root decision**

   OFF returns a3a4; C100 reportedly returns e1e6.

Reconstructed from the Director's record, not original event traces.

A common root principal variation through D14 does not demonstrate internal equivalence through D14.

The two searches may have undergone different ordering, pruning, reduction, history updates or transposition-table effects much earlier without changing the reported root leader.

Three distinct events must therefore be preserved:

| Divergence type                                | Current status         |
| ---------------------------------------------- | ---------------------- |
| Initial numerical state mutation               | Reported at node 7,268 |
| First consequential internal search divergence | Unknown                |
| First visible root-choice divergence           | Reported at D15        |

The D15 OFF and C100 reports are also not observations at identical node counts. This matters when comparing search allocation.

### **5.9 Chess explanation**

The reported native lines are:

**OFF**

`a3a4 b5b4 e1e6 e8e6 b3e6`

**C100**

`e1e6 e8e6 b3e6 g8h8 e6g4`

Both lines involve the rook exchange on e6.

The observable distinction is the ordering of the queenside pawn operation and the rook exchange. That difference is a legitimate starting point for investigating why the move values diverged.

It does not establish that the pawn move itself caused the entire 54 cp difference. The decisive continuation and its relationship to the modified history cell remain unresolved.

### **5.10 Causal confidence determination**

### **Canonical CFA causal-confidence ladder**

C0

**No supported diagnosis**

Current independently authenticated level

C1

**Suspicious computational signature**

Reported; original trace needed

C2

**Signature with plausible chess explanation**

Incomplete

C3

**Targeted counterfactual changes event**

Reported; execution provenance needed

C4

**Qualified equal-budget decision recovery**

Not established; calibration concerns damage

C5

**Independent mechanism recurrence**

Not established

The historical account is compatible with an intervention-induced search regression. The exact downstream causal pathway is not independently established.

Even if all original H4B5 endpoint records are authenticated, the experiment would demonstrate the damage associated with that intervention, not necessarily identify the first history consumer or prove a particular pruning or reduction mechanism.

Furthermore, the canonical C4 gate concerns recovering decision value at equal budget. A documented intervention-induced regression does not satisfy that gate.

This calibration contributes **zero qualifying C4 recovery families**.

## **6. Statistical and methodological limitations**

### **6.1 OTA CORE — independently discovered population concern**

Unlike the original H4B5 archives, the OTA Stage 1 and Stage 2A archives are accessible. I inspected these directly.

This produced a significant finding for CFA-II.

The nine OTA CORE roots are **nine distinct positions, but not nine demonstrably independent families**.

#### **Verified OTA archive identities**

| Archive                | Independently computed SHA-256                                     |
| ---------------------- | ------------------------------------------------------------------ |
| M448 ablation study v4 | `620ffb4f5b35b48ef375f145701c3fd40691d83da52cceb36a8f02b646ed7c4a` |
| OTA Stage 1            | `cfa85417a554c7c8d74fe13b4d987f44b2acc7143d51457afe2d66e26af3b226` |
| OTA Stage 2A           | `3abd6859c233bc87ce4984a4e54af2ba7855550799f1395b4bf6ff66dbf67c2a` |

The M448 archive digest matches the source digest recorded in the OTA Stage 1 plan.

The Stage 1 archive digest matches the source digest recorded in the Stage 2A plan.

The Stage 2A archive passes ZIP CRC verification. Its CORE candidate registry contains the expected canonical plan digest, independently recomputed as:

`86d9e4c1e368bfaa28a9179970afd528ba70abfab9d80d83aa14ec46e9829f89`

This portion of the evidence chain is substantially stronger than the currently accessible H4B5 chain.

### **6.2 Historical engine attribution**

I independently extracted the nine CORE records from `stage2b_candidates.json` and identified the historical moving engine using the corresponding original PGN White/Black headers.

| CORE | Historical moving engine | Played move | D30 reference choice | Historical nodes |
| ---- | ------------------------ | ----------- | -------------------- | ---------------- |
| 01   | M448-ORIGINAL            | c7c6        | c7c6                 | 36,492           |
| 02   | StockfishC               | f8c8        | c1g1                 | 43,622           |
| 03   | Stockfish19              | c3c1        | c3c1                 | 100,068          |
| 04   | QREL-FLOW                | a2a4        | a2a4                 | 70,472           |
| 05   | QREL-FLOW                | e8f7        | d7d6                 | 53,910           |
| 06   | Stockfish19              | e8d7        | f8h6                 | 80,863           |
| 07   | QREL-FLOW                | c4c3        | c4c3                 | 67,097           |
| 08   | M448-SEVENTH             | d7b5        | g6h6                 | 100,086          |
| 09   | Stockfish19              | f6f7        | f6f7                 | 26,584           |

### **Historical moving-engine distribution**

M448 / QREL challengers

**5 roots**

Stockfish19

**3 roots**

StockfishC

**1 roots**

Independently derived from archived CORE records and PGN player headers. Engine labels do not establish executable equivalence.

**Five of the nine historical decisions were made by M448 or QREL challenger engines.**

Only three are attributed to Stockfish19 by the PGNs, with one additional StockfishC decision whose precise native equivalence requires verification.

Five historical moves also agree with the Stage 2A D30 reference choice.

Neither agreement nor disagreement establishes qualified same-root decision regret. The Stage 2A archive explicitly states that forced candidate searches have not been executed.

All nine historical PGNs identify the time control as `300+5`. Historical node expenditure varies considerably.

Therefore, these nine records cannot currently be classified as nine failures of the pinned native 100K search.

### **6.3 OTA family dependence**

### **Actual CORE population structure**

Distinct positions

# **9**

Distinct games

# **6**

Opening identifiers

# **2**

CORE roots grouped by archived opening and game. Orange identifies multiple observations from the same game.

Specific dependencies include CORE-04 and CORE-06 originating from the same game, and CORE-05, CORE-07 and CORE-09 originating from another game.

CORE-07 and CORE-09 are consecutive historical plies, 113 and 112.

This is a particularly strong dependency.

If both positions reveal the same computational signature, counting them as two independent mechanism discoveries would be scientifically unjustified.

The canonical CFA specification describes the discovery population in places as nine families. That terminology requires qualification against the actual archive.

**Recommendation:** retain all nine roots as required, but assign explicit game and opening cluster identities before evaluating recurrence.

Do not silently remove inconvenient roots or retrospectively change the CORE selection.

### **6.4 Selection bias**

OTA Stage 1 selected an outcome-sensitive forensic population, including game-result flips, sequence divergences and turning points.

That is appropriate for discovery. It is unsuitable for estimating the population prevalence of native search deficiencies.

The inspected Stage 2A protocol also establishes:

| Parameter               | OTA Stage 2A          |
| ----------------------- | --------------------- |
| Position mode           | Isolated FEN          |
| Search reference        | D30 MultiPV1          |
| Hash                    | 512 MiB               |
| Node cap                | None                  |
| Historical comparison   | D15 MultiPV2          |
| Same-root forced regret | Not established       |
| Total reported coverage | 1,200/1,200 positions |

The archive reports approximately 13.60 billion actual review nodes, but computational expenditure does not eliminate selection bias or make the resulting evaluations interchangeable with H4B5 successor grades.

The correct use of OTA is to identify promising computational failure hypotheses. It cannot establish their frequency or causal mechanisms without further qualification.

### **6.5 Successful-search control matching**

The canonical CFA specification correctly proposes twelve successful-search control families matched by iteration, depth, move order, remaining budget, phase, move type and search window.

The remaining vulnerability is that the matching procedure is not sufficiently operationalized.

Before control selection, CFA should define the eligible sampling frame, matching variables, permissible distances, replacement policy, handling of unmatched cases and exclusions.

A successful native decision is not automatically evidence that an intervention would be harmful or unnecessary.

Only a tested counterfactual can establish the utility of correction.

Additionally, a deliberately assembled failure/control sample cannot directly estimate deployment precision without representative prevalence information or appropriate weighting.

### **6.6 Hindsight and counterfactual leakage**

The canonical specification explicitly establishes a causal prediction boundary. This is a strong design feature.

However, three leakage pathways require enforcement rather than merely documentation.

| Leakage pathway    | Example                                                                     | Required safeguard                                  |
| ------------------ | --------------------------------------------------------------------------- | --------------------------------------------------- |
| Temporal leakage   | Using a returned score to predict whether an earlier reduction should occur | Feature availability indexed to decision time       |
| Outcome leakage    | Using final referee preference to authorize a live intervention             | Separate oracle diagnosis from deployable predictor |
| Population leakage | Designing and evaluating a predictor on related historical families         | Frozen family-group partitions                      |

H4B5's retrospective RANDOM control also selects from opportunities revealed by the completed native trajectory.

That is permissible as a retrospective matched comparator under the frozen protocol. It is not automatically equivalent to a deployable online random policy.

Future fixed-time comparisons must charge all competitors for the computation necessary to make their selections.

### **6.7 Multiple hypothesis testing**

The canonical taxonomy defines nine failure classes, many potential features and several possible correction types.

This creates a substantial exploratory search space.

Identifying the strongest-looking mechanism after inspecting nine roots does not give that mechanism the same inferential standing as a single hypothesis registered beforehand.

The specification already addresses this partly through fresh validation and a conditional causal-recovery gate.

What remains necessary is a prospective hypothesis registry, explicit disclosure of unsuccessful tests, a frozen primary predictor and appropriate multiplicity handling for any formal significance claims.

There should be no retrospective reinterpretation of H4B5's primary selector.

### **6.8 False-positive burden**

The specification correctly identifies the base-rate problem. The following calculator illustrates why a predictor can possess high sensitivity while still authorizing mostly unnecessary interventions.

### **CFA false-positive burden laboratory**

Hypothetical 10,000 opportunities. Not measured H4B5 results.

Beneficial opportunity prevalence

**2%**

Predictor sensitivity

**80%**

False-positive rate

**10%**

Intervention precision

# **14.04%**

Beneficial interventions

## **160**

False-positive interventions

## **980**

Beneficial opportunities missed

**40**

Correct abstentions

**8,820**

7.13 interventions authorized per beneficial opportunity detected.

Restore specification example

The canonical example produces approximately 14.04% intervention precision despite 80% sensitivity.

The H4B5 archive cannot establish the underlying true prevalence of beneficial opportunities because most eligible events were never tested.

The eventual predictor should therefore be evaluated on both intervention utility and the complete burden of detection, rejected opportunities and harmful or unnecessary actions.

### **6.9 Sample-size limitations**

The original 48-family acceptance criteria are engineering advancement gates. They are not a comprehensive statistical demonstration of superiority or inferiority.

For illustration, the probability of observing zero successes in 48 independent Bernoulli trials is:

\\[ P(X=0)=(1-p)^{48} \\]

Under those assumptions, zero observed successes yields a one-sided 95% upper bound of approximately 6.05% for the success probability.

That calculation is illustrative only. Applying it directly to H4B5 requires assumptions about independent sampling, representative populations and the interpretation of unresolved outcomes.

The experiment establishes zero **reported qualified improvements**, not necessarily zero potentially beneficial corrections.

The nine CORE roots and twelve successful controls are appropriate for exploratory computational archaeology, but insufficient for broad population-level conclusions without a more rigorous sampling framework.

Even three independent successful causal recoveries would justify further investigation, not a general claim about engine strength.

### **6.10 Fixed-node versus fixed-time comparability**

CFA correctly separates 100K-node experiments from eventual 200 ms ARM64 validation.

The distinction is fundamental:

\\[ \text{Equal nodes}\not\Rightarrow\text{Equal runtime} \\]

\\[ \text{Equal runtime}\not\Rightarrow\text{Equal CPU cycles} \\]

The eventual economics study must measure complete end-to-end overhead, including observation, feature extraction, prediction, certification, interventions and rejected opportunities.

Target-device testing must preserve comparable thread and hash settings, thermal conditions, deadline compliance and initialization policy.

The three proposed repetitions per family provide information about timing and outcome variability. They do not increase 48 independent families to 144.

H4B5 has not established mobile economics or CPU-cycle efficiency.

### **6.11 Computational displacement**

The canonical specification correctly requires nonoverlapping root-attributed node intervals.

This is necessary because a corrective intervention may improve the investigation of one move by depriving another move of computation.

\\[ \Delta N_m=N_m^{\mathrm{CORRECT}}-N_m^{\mathrm{OFF}} \\]

A useful causal autopsy should reconcile:

\\[ \sum_m\Delta N_m+ \Delta N\_{\mathrm{unattributed}} = \Delta N\_{\mathrm{total}} \\]

The unattributed term matters where initialization, root-level processing or other operations do not belong cleanly to one candidate's interval.

The h4b-060-18 record currently does not supply such an accounting.

Without it, the description of resource misallocation remains a hypothesis.

### **6.12 Methodology resolution matrix**

| Scientific concern            | Already addressed in CFA design? | Remaining resolution                                |
| ----------------------------- | -------------------------------- | --------------------------------------------------- |
| OTA selection bias            | Partially                        | Separate discovery from prevalence estimation       |
| Historical engine attribution | Yes                              | Authenticate actual actor/build for every root      |
| Successful-control matching   | Partially                        | Freeze executable matching procedure                |
| Family dependence             | Yes in principle                 | Cluster actual OTA roots                            |
| Hindsight-informed features   | Yes                              | Enforce timestamped feature availability            |
| Counterfactual leakage        | Yes in principle                 | Separate oracle and predictor datasets              |
| Multiple hypothesis testing   | Partially                        | Hypothesis registry and inference plan              |
| False-positive burden         | Yes conceptually                 | Representative base-rate measurement                |
| Unresolved accounting         | Yes                              | Authenticate grades and retain sensitivity analysis |
| Fixed-node/time comparison    | Yes                              | Execute separately authorized matched experiments   |
| Computational displacement    | Yes                              | Obtain disjoint candidate-node accounting           |
| Small discovery populations   | Partially                        | Avoid generalization claims                         |
| Premature significance claims | Yes in principle                 | Enforce statistical reporting discipline            |

**Overall CFA methodology finding:** the scientific architecture is substantially better controlled than an unrestricted iterative search-optimization program. Its remaining weaknesses are primarily operational verification, sampling dependence and the transition from retrospective diagnosis to prospective prediction.

## **7. Contradiction and exception register**

| ID       | Exception                                                        | Severity | Disposition                                                                 |
| -------- | ---------------------------------------------------------------- | -------- | --------------------------------------------------------------------------- |
| CFA-E001 | Original H4B5 results ZIP unavailable                            | Critical | Independent experimental closure unresolved                                 |
| CFA-E002 | Original H4B5 referee successor logs unavailable                 | Critical | −54 cp qualification cannot be authenticated                                |
| CFA-E003 | Original calibration move history unavailable                    | High     | Exact search state cannot be reconstructed                                  |
| CFA-E004 | First consequential internal history consumption unidentified    | High     | Causal mechanism unresolved                                                 |
| CFA-E005 | Nine OTA roots described as nine families                        | High     | Actual archive contains six games and two opening identifiers               |
| CFA-E006 | Historical engine attribution heterogeneous                      | High     | Five roots belong to challenger engines; no blanket native attribution      |
| CFA-E007 | Original and pilot referee binaries differ                       | High     | Permitted by protocol; actual grading reference requires authentication     |
| CFA-E008 | Standard corpus validator reads sealed contents                  | High     | Metadata-only verification required for this work order                     |
| CFA-E009 | Grading completeness reported but not independently inspected    | High     | Require queue, raw logs and grade mapping                                   |
| CFA-E010 | Qualified sum/all-family mean differs from qualified-subset mean | Medium   | Preserve explicit denominator                                               |
| CFA-E011 | Zero immediate extra nodes can be mistaken for zero overhead     | Medium   | CPU and elapsed-time evidence required                                      |
| CFA-E012 | Material direct-pair wording differs across descriptions         | Medium   | Preserve executable frozen criterion and report matched subgroup separately |
| CFA-E013 | Retrospective RANDOM uses completed discovery trajectory         | Medium   | Do not characterize it as a live online comparator                          |
| CFA-E014 | Gap range equals maximum permitted tolerance                     | Medium   | Qualifies conditionally; no retrospective tightening                        |
| CFA-E015 | No independent bootstrap or leave-one-family-out reconstruction  | Medium   | Require all 48 original outcome rows                                        |
| CFA-E016 | Executed evaluator identity unavailable                          | Medium   | Source blob verified; actual execution version requires manifest linkage    |

### **7.1 Direct paired-comparison discrepancy**

One subtle discrepancy deserves explicit attention.

The Director's record describes the material direct-win requirement in terms of distinct matched events.

The frozen evaluator computes `material_favor_gap` over the all-family direct-comparison population, while also reporting a separate distinct-matched subgroup.

Same-event identical outcomes cannot contribute material direct wins, but the all-family criterion is not explicitly restricted to the `distinct_matched_random` subgroup.

For H4B5, the reported zero wins means this distinction does not rescue the policy.

Nevertheless, the canonical description should not silently replace the implemented frozen test.

**Disposition:** retain the original executable criterion, report the distinct-matched analysis separately, and document the wording discrepancy.

### **7.2 Referee verification implementation limitations**

The original referee verifier is substantially stronger than relying on summary scores alone. It reconstructs tasks, checks queue identity, parses raw UCI records, compares checkpoints and verifies raw-log hashes.

However, its offline checks cannot independently prove that a particular executable actually generated the archived output.

The inspected verification function also does not explicitly cross-check every recorded script identity and archive member against an exhaustive expected-member inventory.

These are provenance-hardening opportunities, not evidence that fabricated grading occurred.

No code modification is recommended under the present work order.

## **8. Independent PASS/FAIL/UNRESOLVED gate matrix**

For this section, PASS means the stated criterion is supported within the explicitly identified evidence scope. FAIL means the criterion has not been met. UNRESOLVED means the evidence is insufficient to adjudicate it independently.

### **8.1 Preregistration and evidence integrity**

Canonical specification identity

PASS

Original acceptance thresholds recovered

PASS

Evaluator source identity

PASS

Native source commit identity

PASS

Executed search binary identity

UNRESOLVED

NNUE binary authentication

UNRESOLVED

Frozen corpus manifest authentication

UNRESOLVED

Original pilot archive authentication

UNRESOLVED

H4B5 results archive authentication

UNRESOLVED

Referee binary execution identity

UNRESOLVED

Blinded queue identity

UNRESOLVED

Actual grading completeness

UNRESOLVED

### **8.2 Population and calibration**

120-family partition design

PASS

Operational family-exclusion design

PASS

Selector deduplication implementation

PASS

Untested outcomes remain unlabeled in evaluator

PASS

Actual development-family uniqueness

UNRESOLVED

Actual validation/holdout non-use

UNRESOLVED

Actual selector overlap reconciliation

UNRESOLVED

Native history-update arithmetic

PASS

Exact calibration event occurrence

UNRESOLVED

OFF/OBS execution parity

UNRESOLVED

Calibration final actual node counts

UNRESOLVED

Reported referee convergence arithmetic

PASS

Original referee score qualification

UNRESOLVED

First consequential internal divergence

UNRESOLVED

Complete causal explanation

UNRESOLVED

OTA archive linkage

PASS

Nine independent OTA families established

FAIL

### **8.3 Master advancement decision**

| Scientific gate                             | Verdict        | Independent determination                                                |
| ------------------------------------------- | -------------- | ------------------------------------------------------------------------ |
| H4B5 policy acceptance                      | **FAIL**       | Six frozen criteria fail on the reported outcomes                        |
| H4B5 independent experimental integrity     | **UNRESOLVED** | Original raw archives required                                           |
| CFA-I calibration arithmetic                | **PASS**       | Native formula and reported convergence verified conditionally           |
| CFA-I calibration completeness              | **UNRESOLVED** | Missing original history, event and referee witnesses                    |
| Causal mechanism certainty                  | **UNRESOLVED** | Consumption and consequential decision pathway unavailable               |
| CFA-II evidence acquisition                 | **PASS**       | Read-only provenance and population investigation justified              |
| CFA-II full experimental progression        | **UNRESOLVED** | Requires PI authorization and explicit treatment of outstanding evidence |
| CFA-III causal-recovery gate                | **FAIL**       | No qualifying recovery families established                              |
| Predictor construction                      | **FAIL**       | No independently established recurring causal recovery                   |
| Native corrective architecture modification | **FAIL**       | Scientific prerequisites not met                                         |
| Fixed-time deployment readiness             | **FAIL**       | No qualifying equal-time evidence                                        |
| Tournament authorization                    | **FAIL**       | Canonical preceding gates not satisfied                                  |

The canonical CFA specification allows a calibration investigation to document missing causal links rather than fabricate a complete explanation.

I do not interpret missing internal telemetry as an absolute prohibition against beginning read-only CFA-II evidence acquisition.

I do interpret the missing evidence as a prohibition against promoting the calibration case to a confirmed causal mechanism.

## **9. Required remediation**

### **Priority 0 — Recover original H4B5 evidence**

### **Independent audit remediation checklist**

0/8

**S019-SCR-h4b5-results.zip**

Original manifest, discovery/action logs, selection and blind queue.

**Original H4B5 referee-results ZIP**

Raw successor UCI logs, grades, task identities and referee protocol.

**Original H4B5 evaluation output**

report.json and opportunities.jsonl, linked to the original archive digest.

**Original H4B pilot results ZIP**

Verify the exact frozen pilot identity and used-family population.

**Original H4B pilot referee ZIP**

Preserve the separate historical grading reference.

**Corpus manifest and metadata-only partition certificate**

No sealed position contents required or authorized.

**Native binary, NNUE and referee executable identities**

Original files or independently witnessed digests and build provenance.

**Original H4A2 evidence and S019-F reference archive**

Authenticate the historical benchmark and reference chain.

All items currently require recovery or independent authentication for this audit. Checkboxes can be used to track subsequent receipt.

The first three items would permit substantial independent reconstruction without a single additional engine search.

### **Priority 1 — Recalculate the complete family-level experiment**

Once the raw evidence is supplied, reconstruct the 48-family outcome table independently of the historical evaluator summary.

Each row should include family identity, OFF move, selected event, active action, final intervention move, actual node counts, referee task identities, exact D26/D28/D30 grades, qualified gain, risk score and paired RANDOM outcome.

Reconcile the resulting table against every frozen gate, selector overlap, unique action count, grading coverage, bootstrap interval and leave-one-family-out calculation.

Any discrepancy must be recorded rather than resolved by choosing the more favorable value.

### **Priority 2 — Authenticate h4b-060-18**

Recover the original witnesses named in the Director's record.

| Required member                     | Purpose                                            |
| ----------------------------------- | -------------------------------------------------- |
| `positions.jsonl`                   | Original development position and complete history |
| `manifest.json`                     | Configuration, identities and actual counters      |
| `h4b-060-18-trials.json`            | Exact event and certificate                        |
| `h4b-060-18-OFF.uci.txt`            | Native root trajectory                             |
| `h4b-060-18-DISCOVERY.uci.txt`      | Observation parity                                 |
| `h4b-060-18-e0001-OBS.uci.txt`      | Event-matched sham trajectory                      |
| `h4b-060-18-e0001-C100.uci.txt`     | Intervention root trajectory                       |
| `h4b-060-18-e0001-C100.stderr.txt`  | Native mutation and resource accounting            |
| `blind-referee-queue.json`          | Deduplicated task identities                       |
| `referee-mapping.json`              | Mapping of calibration moves to referee tasks      |
| Relevant raw successor referee logs | Exact checkpoints, score bounds and PVs            |

This should precede any request for new referee grading.

### **Priority 3 — Establish OTA provenance registry**

Preserve all nine CORE roots.

For each, record the actual moving engine, historical executable and network identity, historical budget, full move history, game cluster, opening cluster, historical decision, Stage 2A reference and current qualification status.

The already inspected archive is sufficient to begin this registry without new engine execution.

Do not classify historical challenger-engine decisions as native Stockfish failures.

### **Priority 4 — Resolve the internal causal mechanism**

If the original calibration traces prove insufficient, a separately authorized passive observation experiment may become scientifically justified.

The minimum required evidence is:

- Exact reads and overwrites of the certified continuation-history cell.
- Search context identifying its first consumption.
- The corresponding control-flow, ordering, depth or pruning decision.
- Disjoint candidate-specific node attribution.
- OFF/OBS parity and explicit trace-overflow detection.

This is a potential diagnostic requirement, not authorization to modify native source or run additional searches.

The proposed four-search calibration ceiling remains an authorization ceiling for the PI to consider, not a standing compute allocation.

## **10. Independent recommendation to the Principal Investigator**

### **10.1 Retain the negative H4B5 policy decision**

I recommend retaining the decision:

\\[ \boxed{\text{DO NOT ADVANCE GAP–C100}} \\]

The reported outcomes fail the original preregistered criteria by substantial margins across qualified gain, risk-adjusted utility, improvement count, improvement/regression ratio and selector discrimination.

Nothing recovered in this audit justifies reversing that decision or substituting MemoryGap or RANDOM as the retrospective primary selector.

The scientific closure should be described precisely:

**H4B5 is closed for policy advancement on the reported results, with independent raw-evidence authentication outstanding.**

This is narrower than declaring that the complete experiment has been independently reproduced.

### **10.2 Keep calibration causality unresolved**

The reported calibration history update is mathematically correct under the exact pinned native update formula.

The reported referee gaps satisfy the frozen convergence tolerance.

But the original event execution, full move history, raw referee qualification and first consequential internal search divergence are not independently authenticated.

I recommend preserving the calibration case with that explicit limitation rather than elevating it to a confirmed diagnosis of continuation-history interference.

### **10.3 Permit limited CFA-II evidence acquisition**

I recommend the following progression.

**CFA-I — Documentary closure**

PARTIAL

Preserve negative policy result; recover missing original witnesses.

**CFA-II — Read-only evidence acquisition**

ELIGIBLE

Authenticate actors, histories, game clusters and reference evaluations.

**CFA-II — Native reproduction**

GATED

Requires explicit authorization and qualified evidence protocol.

**CFA-III — Causal recovery**

NOT MET

No qualifying independent causal recoveries established.

**Predictor and native architecture**

DEFER

Require recurring causal evidence before implementation.

### **10.4 Correct the OTA independence assumption before further inference**

The most consequential new finding from this independent audit is not the reconstruction of the H4B5 risk mean.

It is the actual structure of the OTA discovery population:

**Nine positions. Six games. Two opening identifiers. Five historical decisions by challenger engines.**

This finding is derived directly from the accessible OTA archive and historical PGN records, not from another agent's conclusions.

The CFA-II recurrence gate must account for this dependence. In particular, CORE-07 and CORE-09 cannot reasonably be treated as independent confirmations of a shared mechanism merely because they have different root identifiers.

This does not invalidate the OTA research. It clarifies what that research can legitimately establish.

### **10.5 Audit expenditure and compliance**

New engine searches

# **0**

New search nodes

# **0**

New referee tasks

# **0**

Repository writes

# **0**

No native architecture modifications

No code changes

No holdout position access

No sealed validation position access

No retrospective threshold changes

No primary selector substitution

### **10.6 Auditor limitations and discretionary decisions**

The original H4B5 experimental ZIP, referee ZIP, corpus manifest and evaluator output were not available in the evidence I could access. Consequently, this is an independent protocol, provenance and conditional numerical audit, not a complete raw-result replication.

I introduced the E1–E4 evidence labels, exception identifiers and split between read-only CFA-II acquisition and experimental progression as audit reporting conventions. They do not modify the frozen scientific criteria.

I inspected the OTA CORE archive and PGN actor metadata as an additional population-integrity check within Task E. I did not conduct new chess searches or independently replay every OTA history for legality.

The independently recovered repository code establishes intended experimental safeguards. It does not establish that every safeguard passed during the historical execution.

## **Final scientific disposition**

| Investigation                            | Status                           |
| ---------------------------------------- | -------------------------------- |
| H4B5 negative policy decision            | **RETAIN**                       |
| Independent H4B5 integrity certification | **PENDING RAW EVIDENCE**         |
| CFA-I regression calibration             | **PARTIALLY VERIFIED**           |
| Full causal mechanism                    | **UNRESOLVED**                   |
| OTA provenance acquisition               | **PROCEED**                      |
| New engine searches                      | **NOT AUTHORIZED BY THIS AUDIT** |
| Predictive policy construction           | **DEFER**                        |
| Native corrective architecture           | **DO NOT MODIFY**                |

A rigorously documented negative experiment is a legitimate scientific achievement. H4B5 need not produce a successful selector to contribute valuable knowledge to LOBE.

Its most useful contribution may be establishing precisely why a computational intervention that is mechanically controllable is not necessarily predictively valuable.

The next objective should not be to rescue the original reinforcement hypothesis. It should be to identify a reproducible computational deficiency, establish its causal mechanism, and demonstrate that correcting it recovers decision value within the original resource budget.

**Scientific confidence must advance with evidence, not with architectural ambition.**

**Submitted to:** Research Director and Principal Investigator\
**Work order:** CFA-I-003\
**Role:** Independent Scientific Auditor\
**Disposition:** Audit submitted — outstanding evidence exceptions retained.
