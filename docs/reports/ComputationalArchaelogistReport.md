CFA-I-001 — Computational Regression Autopsy
Revision II: Primary archive recovery
The additional GitHub files resolve several of the most important evidence gaps in our original investigation. Both original H4B5 archives are now accessible, including the native intervention journal and the previously missing D30 referee principal variations.

We can now verify the intervention, the observation-only controls, the final regression and the concrete chess-level differences using primary evidence rather than relying on the Director's historical summary.
Primary results archiveAuthenticated
522 archived members
Referee regression−54 cp
Original successor grades recovered
Native history mutation3579 → 4009
Original transaction journal recovered
Referee archiveRecovered
19 of 19 completed tasks


Remaining scientific question: Which subsequent consumption of the modified continuation-history entry first altered the native search trajectory?

1. Evidence recovery and authentication
All four newly supplied reference files were located in research/engine/evidence/CFA.
Artifact	Size	Recovery
S019-SCR-h4b5-results.zip	3,481,630 bytes	Recovered
S019-h4b5-referee-20261203-100210-referee-results.zip	90,885 bytes	Recovered
H4B-corpus-manifest.json	7,601 bytes	Located
H4B5-report.json	97,382 bytes	Located

1.1 Cryptographic verification
VERIFIED — The original H4B5 results archive exactly matches the Director's recorded SHA-256.

Computed directly from the recovered ZIP bytes:
a1fb451a2699a98fd045cee7a85eb8c57315beafd7f8b46434d221636d9ba9d5


The archived frozen corpus manifest also matches the expected digest:
e961b15a9f5eaec557b8609a37999df6fa28349f68df4a56e8e2d11be4d33575


The referee archive's blinded task queue matches the recorded queue identity:
9ae36f105de8a448376516349aa7bc99786cbb40c74db1b7c6418cc3692b6676


The newly computed SHA-256 of the referee ZIP itself is:
a1982466650254bc349a12b62fc325b389a1c52200938cd1adb1082c81b3b506


This last digest should be added to the Director's evidence register. No previously established referee ZIP digest was available against which to compare it.
Provenance relationship	Result
Original results ZIP ↔ Director's record	Match
Archived corpus manifest ↔ frozen digest	Match
Referee queue ↔ recorded queue digest	Match
Referee protocol ↔ results ZIP digest	Match
Referee executable identity ↔ Director's record	Match in metadata
Calibration raw successor logs ↔ recorded per-task hashes	All three match

This substantially strengthens the chain of custody. The executable and NNUE identities remain documented metadata rather than independently hashed executable bytes.
1.2 A minor provenance discrepancy resolved
The standalone H4B-corpus-manifest.json uploaded to GitHub is 7,601 bytes, whereas the corresponding archived manifest is 7,739 bytes.

Their raw SHA-256 values differ. However, after normalizing CRLF and LF line endings, their contents are identical.

VERIFIED — Line-ending normalization, not a substantive manifest change.

The archived manifest remains the authoritative byte-level witness.

The GitHub evaluator report also exactly matches the previously recovered Library copy, with SHA-256:
076e0eac8ca0d2dd1c324afcbc7e001c9d73b609c0b0c6307cb5f24f79b5efc7



2. Native intervention — full authentication
The original C100 stderr journal is now available.
LOBE_H1 mask=4 count=4 parsed=1 attempted=1
validated=1 applied=1 changed=1
stop_before=96 stop_after=96
nodes_before=7268 nodes_after=7268 score=-1649

LOBE_H1_MUT seq=2 table=3 context=85
a=11 b=58 before=3579 bonus=488 after=4009


VERIFIED — Exactly one intended history mutation was recorded.

The four-entry reconstruction plan was:
Table	Before	Requested bonus	Planned after	Applied
Main history	213	695	888	No
Low-ply history	3,123	483	3,397	No
Continuation history	3,579	488	4,009	Yes
Pawn history	7,908	749	7,934	No

Only the continuation-history entry was modified by the selected intervention.
2.1 New finding: exact cached reply
The raw certificate records:
tt_move=3194
tt_depth=10
tt_bound=2
tt_value=1649
tt_eval=2193
successor_hit=1
successor_value=-1649
successor_valid=1
restored=1
moves=1
probes=2


The encoded move is:
\[
3194=49\times64+58
\]

Square 49 is b7, and square 58 is c8.

The certified reply was therefore b7c8 — Black's bishop retreat from b7 to c8.
Authenticated memory relationship
White candidate31. f3

Certified Black reply31... Bc8



Continuation-history association+430 history units

This identification will become particularly important when we examine the independent referee's preferred continuation.
2.2 Exact position keys
The native journal supplies the previously missing keys:
Position	Native position key
Child following f2f3	15969731413078834860
Successor following b7c8	8894655960337395817
Original scoped mutation digest	8434822133768547146

These 64-bit values were preserved from the raw textual journal rather than rounded through floating-point JSON representations.

3. Native behavior before intervention
The original scoped provenance records for OBS and C100 agree exactly.
Original child property	OBS	C100
Requested depth	10	10
Post-hindsight depth	10	10
Effective recorded depth	10	10
Native return reason	13	13
Child return	+1649	+1649
Captured nodes	17	17
Main search calls	13	13
Qsearch calls	9	9
TT probes	19	19
TT writes	18	18
Changed TT writes	18	18
History operations	21	21
Changed history operations	21	21
Correction-history changes	0	0
Stop counter before	9	9
Stop counter after	96	96

The pinned source identifies return reason 13 as Full, rather than an immediate TT return.

Source: lobe_replay.h, native return classification.

This matters because the original reduced child search had already performed native TT and history mutations before our intervention.

The C100 transaction was applied to that resulting native computational state.

VERIFIED — The original child provenance matches between OBS and C100.

The certificate then reconstructed a fresh TT-supported history plan without another recursive search. The two diagnostic probes and one reversible move were shared by OBS and C100.

The immediate difference between these two arms is the single selected continuation-history write.
3.1 Units and score perspective
The archived numerical values have three distinct interpretations:
Quantity	Value	Units
Root reduced fail-low	−1649	Internal search value
Child return	+1649	Internal search value, opposite perspective
Requested history bonus	+488	Native history units
Actual history increase	+430	Native history units
Qualified decision regression	−54	Referee UCI centipawns

None of the history quantities should be interpreted as centipawns.

4. OFF / DISCOVERY / OBS / C100 alignment
I independently normalized the archived scored UCI lines by removing elapsed time and NPS while retaining scores, depths, node counts, hash occupancy, tablebase hits, PVs and final moves.
OFF versus whole-root DISCOVERY
Exact normalized parity

OFF versus event-matched OBS
Exact normalized parity

OBS versus C100 original child provenance
Exact recorded parity

OFF versus C100 through D14
14 identical scored reports


VERIFIED — Observation-only controls preserve native reported behavior in this case.
4.1 Complete recovered root trajectory
Depth	OFF / OBS move	OFF / OBS cp	OFF / OBS nodes	C100 move	C100 cp	C100 nodes
1	b3e6	−352	36	b3e6	−352	36
2	e1e6	−495	157	e1e6	−495	157
3	e1e6	−495	190	e1e6	−495	190
4	e1b1	−507	259	e1b1	−507	259
5	c2c3	−411	534	c2c3	−411	534
6	e1e2	−520	697	e1e2	−520	697
7	a3a4	−390	1,021	a3a4	−390	1,021
8	a3a4	−538	1,991	a3a4	−538	1,991
9	c2c4	−550	2,951	c2c4	−550	2,951
10	c2c4	−533	3,447	c2c4	−533	3,447
11	c2c4	−551	4,735	c2c4	−551	4,735
12	c2c4	−515	7,914	c2c4	−515	7,914
13	a3a4	−511	28,085	a3a4	−511	28,085
14	a3a4	−563	39,718	a3a4	−563	39,718
15	a3a4	−563	81,599	e1e6	−591	100,100
16	a3a4	−563	100,120	—	—	—

No mate scores or explicit upperbound/lowerbound qualifiers appear in these scored reports.

The D16 OFF report must not automatically be interpreted as evidence that a full uninterrupted depth-16 iteration completed.
Reported search evaluation trajectory

OFF / OBSC100

-640 cp-560 cp-480 cp-400 cp-320 cp12345678910111213141516















Intervention occurs during iteration 12. Both scored trajectories remain identical through D14.
4.2 Where the computational cost becomes visible
Nodes between reported D14 and D15 checkpoints
OFF

41,881




C100

60,382





Additional interval nodes18,501

Relative interval increase44.18%


Differences between reported checkpoints, not independently measured candidate-specific allocations.
The native OFF arm reached its D15 report with 18,401 nominal nodes remaining. C100 reached its D15 report after exceeding the nominal cap by 100 nodes.

SUPPORTED — A late-budget computational displacement is visible at the root-reporting level.

We cannot yet identify the candidate, descendant or search branch responsible for those additional 18,501 interval nodes.

5. Recovered candidate lifecycle
The whole-root DISCOVERY archive contains 20 observed eligible reduced fail-low visits, of which six are C100-actionable.

This is not a complete record of all root visits.
5.1 Iteration 12 following the intervention point
The following are recovered native DISCOVERY observations.
Event	Candidate	Rank	Internal return	Child nodes	Actionable
1	f2f3	8	−1649	17	Yes
2	g2g4	10	−1772	14	No
3	h2h4	11	−1675	114	Yes
4	b3a2	12	−1657	55	Yes
5	b3a4	13	−1649	0	No
6	b3c4	14	−1771	9	No
7	b3d5	15	−1670	1	No
8	e1d1	19	−1838	5	No
9	e1f1	20	−1767	0	No
10	e1e2	21	−1649	53	Yes
11	e1e3	22	−1737	11	No
12	e1e4	23	−1900	15	No
13	e1e5	24	−1893	15	No
14	g2g3	25	−1673	141	Yes
15	h2h3	26	−1665	125	Yes

All these observations have nominal child depth 11, reduced depth 10 and alpha −1649 internal units.

The selected f2f3 event was the first actionable opportunity. Its selection is consistent with the frozen GAP rule.
5.2 Subsequent native iteration 13
Event	Candidate	Rank	Internal return	Child nodes
16	f2f3	22	−1753	3
17	e1e4	23	−1684	16
18	e1e5	24	−1736	15
19	f2f4	25	−1734	3
20	g2g4	26	−1774	17

Nominal child depth is 12, reduced depth 11, and alpha −1636.

None of these five events received an actionable certificate.
5.3 Important observation: f3 loses native ordering priority
Native f2f3 candidate progression
Iteration 12Rank 8
17 captured nodes

Zero-margin rejection


Iteration 13Rank 22
3 captured nodes

117-unit rejection margin




This is a newly recovered native candidate lifecycle.

However, there is no corresponding whole-root C100 DISCOVERY stream. Consequently, we cannot establish whether C100 preserved or changed this later f2f3 ordering and node expenditure.

The archive also does not expose complete lifecycle accounting for a3a4 and e1e6.

UNRESOLVED — Post-intervention candidate-specific trajectory alignment.

6. Independent referee evidence — now recovered
This is the most consequential improvement to the original autopsy.

The blinded task mapping establishes the exact relationship between the two final root decisions and their archived successor evaluations.
Root move	Blinded task ID prefix
a3a4	b0a641f46e2e36c2…
e1e6	16f88b5a3b88b241…
g2g3 — RANDOM comparison	2392dc0be6c7bace…

All three corresponding raw UCI log hashes match their grade records.

The raw commands contain the original 60-ply position history followed by the selected successor move. The referee was not supplied only the isolated calibration FEN.
6.1 Exact raw referee grades
The raw successor searches report Black's perspective. Negating those scores gives White's original-mover evaluation.
Depth	a4: Black perspective	Rxe6: Black perspective	a4: White perspective	Rxe6: White perspective	Action gap
26	+650	+719	−650	−719	−69
28	+662	+720	−662	−720	−58
30	+678	+732	−678	−732	−54

All six relevant checkpoints are exact, unbounded, non-mate centipawn reports.
Independent successor evaluation

31. a431. Rxe6

-750 cp-720 cp-690 cp-660 cp-630 cp262830
















D26 gap−69

D28 gap−58

D30 gap−54


White's perspective, independently recovered from original successor logs.
VERIFIED — Material regression passes the original qualification protocol.

The 15 cp range exactly meets the frozen convergence tolerance. The D30 regression exceeds the 25 cp material threshold but remains below the 75 cp major threshold.
6.2 Actual historical referee expenditure
Successor	D26 nodes	D28 nodes	D30 nodes
a3a4	5,151,563	14,575,256	35,685,210
e1e6	8,628,578	27,162,935	30,552,019
g2g3	19,357,105	31,107,341	51,242,116

The complete historical referee archive records 296,551,149 nodes across 19 completed tasks.

These searches have already been performed. No additional referee expenditure was incurred by this investigation.

7. The chess-level explanation
7.1 Referee-critical continuation recovered
For the native decision 31. a4, the independent referee consistently prefers:
\[
\boxed{31\ldots Bc8}
\]

at all three required depth checkpoints.

For the intervention decision 31. Rxe6, the referee consistently prefers:
\[
\boxed{31\ldots Rxe6}
\]

The continuations reveal materially different defensive resources for White.
Original D30 referee PV explorer

Native a4 · −678 cpC100 Rxe6 · −732 cp



Initial position




Ply 0 of 31 · Original archived referee continuation31. a3a4b7c832. a4b5a6b533. h2h4g8g734. c2c4b5b435. c4c5e8e736. c5c6e7c737. b3a4c7a738. a4b3b2c339. e1d1g7f740. d1d8a7c741. b3a4f7e742. d8d1e6e543. d1d5c8e644. d5b5c7c845. b5b7e7f646. b7h7

7.2 Why 31. a4 retains greater defensive resources
Native D30 continuation
31. a4 Bc8
32. axb5 axb5
33. h4 Kg7
34. c4 b4
35. c5 Re7
36. c6
    
    −678 cp
    White retains the rook and generates an advanced passed c-pawn.


C100 D30 continuation
31. Rxe6 Rxe6
32. Bxe6+ Kg7
33. c4 Bxa3
34. cxb5 axb5
35. g4 Kf6
    
    −732 cp
    White loses the a-pawn after rook liquidation and faces Black's active king and bishop pair.



The material balance immediately after the rook exchange remains unfavorable to White because Black retains the extra bishop.

The native move creates a different defensive structure: queenside pawn exchanges, an advanced c-pawn and opportunities for rook activity.

The D30 native PV later includes Rd8, Rd5, Rxb5, Rxb7 and Rxh7. These are actual archived continuations, not newly generated search results.

Conversely, in the intervention PV, Black's bishop captures White's a3 pawn. White no longer possesses a rook to generate equivalent activity.
7.3 The a3-pawn is a recurring distinguishing feature
The referee's Rxe6 successor PV contains ...Bxa3 at every required checkpoint.
Referee depth	Native a4 continuation	Intervention Rxe6 continuation
D26	...Bc8, axb5, axb5	...Rxe6, Bxe6+, ...Kg7, f3, ...Bxa3
D28	...Bc8, axb5, axb5	...Rxe6, Bxe6+, ...Kg7, c4, ...Bxa3
D30	...Bc8, axb5, axb5	...Rxe6, Bxe6+, ...Kg7, c4, ...Bxa3

SUPPORTED — Chess-level explanation.

The regression is consistent with premature rook liquidation and deterioration of White's queenside defensive resources.

The repeated appearance of ...Bxa3 across all three referee checkpoints provides substantially stronger evidence than our earlier speculation based only on shallow PVs.

It still does not establish that this individual pawn loss accounts for the entire 54 cp difference. Rook activity, king activity, pawn structure and bishop mobility are interacting factors.

8. A particularly interesting archaeological discovery
The exact Black reply reinforced by the intervention is also the reply preferred by the independent referee against the superior native root move.
Intervention certificate31. f3
...Bc8
History entry reinforced

Independent referee31. a4
...Bc8
Preferred at D26, D28 and D30



Same chess move. Different continuation-history contexts.

This is an experimentally grounded connection that deserves attention.

However, there is a crucial distinction:
- Following f3, the previous-piece context is white pawn to f3 — context 85.
- Following a4, the previous-piece context is white pawn to a4 — context 88.
The immediate continuation-history entries for these two move sequences are therefore different.

The fact that both sequences contain ...Bc8 does not demonstrate that the modified cell was consumed in the referee-preferred a4 continuation.

A matching context could arise deeper in the search through subsequent pawn moves to f3, but that requires runtime evidence.
Scientific interpretation
VERIFIED: The intervention reinforced the f3 → ...Bc8 association.

VERIFIED: The referee consistently preferred a4 → ...Bc8.

HYPOTHESIS: Shared continuation-memory activity involving this bishop retreat may have influenced downstream computation.

UNRESOLVED: Whether that relationship actually mediated the regression.

This is precisely the kind of distinction CFA must preserve: a recognizable computational and chess relationship is valuable, but correlation is not yet causation.

9. Revised failure classification
CFA class	Revision II disposition
F01 — Late candidate discovery	Hypothesis
F02 — Excessive search reduction	Hypothesis
F03 — Premature pruning	Hypothesis
F04 — Convergence instability	Root trajectory change verified; causal role unresolved
F05 — Resource misallocation	Aggregate checkpoint displacement supported; candidate attribution unresolved
F06 — Evaluation deficiency	Not established
F07 — Horizon limitation	Hypothesis
F08 — Memory interference	Strengthened candidate mechanism; specific consumption unresolved
F09 — Incomplete explanation	Retained as primary internal-mechanism classification

The recovered data substantially strengthen the decision-level causal attribution to the selected intervention.

The case has now established:
Authenticated native baseline

Observation-only parity

Matched original child provenance

Single intended history mutation

First consequential history consumption

Specific candidate allocation displacement

Changed final root decision

Independent qualified regression

Supported chess-level explanation


The unresolved internal mechanism should remain at a provisional C2 ceiling: an identified computational signature accompanied by a supported, though not exhaustive, chess-level explanation.

No C4 corrective recovery has been demonstrated.

10. What evidence is still missing?
The previously requested primary archives are no longer blockers.

The remaining limitation is principally telemetry granularity, rather than archive availability.
Required observation	Current status
Original intervention journal	Recovered
Complete calibration position history	Recovered
Frozen corpus manifest	Authenticated
OFF/OBS/C100 UCI traces	Recovered and compared
Raw referee successor PVs	Recovered
Exact referee checkpoint grades	Verified
First post-intervention read of the modified cell	Not recorded
First post-intervention overwrite	Not recorded
Resulting branch or ordering change	Not recorded
Complete active-arm candidate lifecycle	Not recorded
Candidate-specific resource displacement	Not recorded

The H4B5 active search records the selected event and final trajectory, but it does not record every subsequent descendant-level consumption of the continuation-history table.

Further analysis of the same root reports cannot manufacture that missing information.

11. Smallest justified additional observation
The next diagnostic target can now be defined much more precisely.

It is not necessary to observe all history tables or all search events.

The proposed observer should watch the single address:
continuationHistory[0][0][1][21][11][58]


Beginning immediately after node 7,268, it should identify the first subsequent read or write and record:
Observation	Purpose
Exact position key	Identify the computational context
Root candidate and current move	Locate the affected subtree
Consumed history value	Establish persistence of the mutation
Native consumer and resulting decision	Distinguish ordering, reduction, pruning or other pathways
Requested and effective depth	Measure actual search consequences
Alpha, beta, return and bound	Preserve search semantics
Disjoint candidate node intervals	Quantify resource displacement
Subsequent overwrite	Determine whether the original mutation survives

The first read is not necessarily the first consequential read. Observation must continue until the altered value changes a search decision, is overwritten without consequence, or the search terminates.

No replay or implementation is authorized by this report.

12. Recommendation to the Research Director
CFA-I revised scientific verdict
Primary archive recovery
Complete for the principal calibration evidence


Decision-level regression
Authenticated and independently qualified


Chess explanation
Supported by original D26/D28/D30 referee continuations


Internal causal mechanism
First consequential consumption remains unresolved


I recommend accepting CFA-I Revision II as a substantially completed archive-based calibration, with one explicitly retained internal-causality research question.

The original H4B5 GAP–C100 policy should remain scientifically closed. Its negative utility result has not changed.

The immediate recommendation is to preserve the recovered evidence and prepare the narrowly scoped observability proposal for separate Principal Investigator consideration.
Research expenditure
Restricted activity	Executed
New engine searches	0
New deep referee searches	0
Native source modifications	0
Repository writes	0
Predictor development	0
Sealed validation or holdout position inspections	0

Remaining limitations and methodological decisions
I authenticated the original ZIPs and extracted the calibration records directly from their binary contents. I preserved large native position keys from the textual journals and used the original archived referee grades and UCI lines.

A complete independent replay of every move in the historical game and all referee PVs through a chess legality library was not performed because python-chess was unavailable in the offline analysis environment. The PV explorer is a reconstruction of the archived moves, not a new chess evaluation.

I have also deliberately retained F09 as the primary internal-mechanism classification rather than prematurely declaring F08 proven.

Closing scientific finding
The recovered evidence now establishes that one certified continuation-history modification, increasing a single entry by 430 native history units, changed the final decision under the same nominal 100,000-node constraint.

It also establishes that the inferior decision surrendered important queenside defensive resources and rook activity, producing a qualified −54 cp regression.

What remains unknown is how the modified memory redirected the search sufficiently to cause that decision.

We have authenticated the intervention, its experimental consequence and the chess-level loss. The next frontier is identifying the precise computational event connecting them.

CFA-I-001 — Revision II submitted to the Research Director.

# **CFA-I-001 — Computational Regression Autopsy**

**LOBE | Computational Failure Archaeology**

| Research parameter        | Record                                                                                               |
| ------------------------- | ---------------------------------------------------------------------------------------------------- |
| Work order                | CFA-I-001                                                                                            |
| Appointment               | Computational Archaeologist                                                                          |
| Reporting authority       | Research Director                                                                                    |
| Repository                | `walterniemi/LOBE`                                                                                   |
| Calibration case          | `h4b-060-18`                                                                                         |
| Investigation date        | December 3, 2026                                                                                     |
| Experimental lineage      | S019-SCR → H4B5                                                                                      |
| Investigation method      | Offline evidence recovery, numerical verification, static source inspection and chess reconstruction |
| Computational expenditure | Zero new engine searches                                                                             |

Reported referee regression

## **−54 cp**

Qualified D30 comparison

Continuation-history mutation

## **+430**

Native history units

Evidence recovered

# **Evaluator report**

Original report.json recovered and inspected

Internal causal mechanism

# **Unresolved**

CFA-F09; CFA-F08 candidate

**Research restrictions preserved**

0 new searches · 0 source modifications · 0 repository writes · 0 sealed positions inspected

# **1. Executive scientific finding**

## **1.1 Principal conclusion**

**SUPPORTED — Intervention-induced material decision regression.**

The recovered H4B5 evaluator output independently corroborates the Research Director's recorded result: the GAP-selected C100 intervention at event `e0001` changed the returned root decision from `a3a4` to `e1e6`, with a qualified referee regression of −54 cp.

The recorded intervention is consistent with a valid native continuation-history transformation. Its numerical effect and semantic memory address can be independently established from the pinned source.

However, the available evidence does not identify the first subsequent consumption of that modified history entry that altered a search decision.

Consequently, the investigation establishes a reported intervention-to-outcome relationship, but not the complete internal mechanism mediating that relationship.

## **1.2 Scientific disposition**

**Native computational state**

OFF / DISCOVERY / OBS parity reported

**C100 continuation-history intervention**

# **3579 → 4009**

Node 7,268 · Event e0001

Arithmetic independently verified

**Missing causal link**

First consequential memory consumption or overwrite

UNRESOLVED

**Native OFF**

# **a3a4**

100,120 final nodes

**GAP–C100**

# **e1e6**

100,100 final nodes

Evaluator-qualified decision difference

# **−54 cp**

The appropriate primary classification is **CFA-F09 — Incomplete explanation**, with CFA-F08 — Memory interference as a credible but unconfirmed upstream mechanism.

This case contributes **zero qualifying native-deficiency families** toward CFA-III's proposed causal recovery requirement.

# **2. Evidence inventory and provenance**

## **2.1 Required reading**

The complete canonical CFA specification, including all 16 parts and 50 numbered sections, was retrieved and reviewed before the computational investigation.

| Source                                                                                                                                                                                                | Status                       |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| [Canonical CFA specification](https://github.com/walterniemi/LOBE/blob/main/docs/reports/spec.md?utm_source=chatgpt.com)                                                                                           | Reviewed in full             |
| [S019-SCR specification](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/experiments/S019-SCR/SPEC.md?utm_source=chatgpt.com)                                                  | Reviewed through Increment X |
| [Director's decision record](https://github.com/walterniemi/LOBE/blob/research/cfa-director/Stockfish2LOBE/evidence/CFA-I-director-record.md?utm_source=chatgpt.com)                                  | Reviewed                     |
| [H4B5 preregistered criteria](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/evidence/S019-H4B5-preregistered-criteria.json?utm_source=chatgpt.com) | Recovered                    |
| [H4B5 runner documentation](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/RUN_H4B5.md?utm_source=chatgpt.com)                 | Reviewed                     |
| S019 historical evidence summaries                                                                                                                                                                    | Reviewed                     |
| [OTA Stage 2A protocol](https://github.com/walterniemi/LOBE/blob/4b97b3fd445ede8716b7d9308fb837a276f862ca/research/engine/ota/README.md?utm_source=chatgpt.com)                                       | Reviewed                     |
| [Arena integration](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/research/engine/SANI_ARENA.md?utm_source=chatgpt.com)                                           | Reviewed                     |
| [Native Engine Engineer report](https://github.com/walterniemi/LOBE/blob/main/docs/reports/NativeEngineEngineerReport.md?utm_source=chatgpt.com)                                                                   | Cross-checked                |
| [Independent Scientific Auditor report](https://github.com/walterniemi/LOBE/blob/main/docs/reports/IndependentScientificAuditorReport.md?utm_source=chatgpt.com)                                                   | Cross-checked                |

The governing source identities are:

| Object                                   | Commit                                     |
| ---------------------------------------- | ------------------------------------------ |
| Canonical CFA revision cited by Director | `d4ff8ff3acd902837a315f25d81b5b5842847e24` |
| H4B5 experimental runner                 | `153b4f05fc3c49d34a55e558fe216901e452010f` |
| Pinned native source                     | `922bbe7f71765180e4d1271345c9311cb4dc7bcf` |

## **2.2 New evidence recovered**

**VERIFIED — Original evaluator output recovered.**

I located and materialized the original `report.json` from the accessible Library. This is an improvement over the evidence availability documented in the earlier Independent Scientific Auditor report.

**report.json**

97,382 bytes · h4b5-evaluation-v1

Recovered and inspected programmatically

Independently computed SHA-256

076e0eac8ca0d2dd1c324afcbc7e001c9d73b609c0b0c6307cb5f24f79b5efc7

Open recovered evaluator report

The evaluator contains case-specific outcomes, selector identities, referee gaps, certificate costs, paired comparisons and the frozen experimental protocol.&#x20;

report.json



Its internal `source_results_sha256` matches the Director's expected H4B5 archive identity.

That is a successful metadata cross-check, **not** verification of the original ZIP bytes.

## **2.3 Primary evidence recovery status**

| Evidence                          | Status                  |
| --------------------------------- | ----------------------- |
| Original H4B5 results ZIP         | Unavailable             |
| Evaluator `report.json`           | Recovered               |
| Evaluator `opportunities.jsonl`   | Unavailable             |
| OFF raw trace                     | Unavailable             |
| DISCOVERY raw trace               | Unavailable             |
| Event-matched OBS raw trace       | Unavailable             |
| C100 raw trace                    | Unavailable             |
| Native intervention journal       | Director's summary only |
| Frozen corpus manifest            | Expected hash recovered |
| Full calibration position history | Unavailable             |
| Blinded referee task queue        | Expected hash recovered |
| Referee task mapping              | Unavailable             |
| Raw successor evaluations and PVs | Unavailable             |

Seven mounted ZIP archives were inspected at the member-inventory level. They concern Forge, Flow, Magnitude, Relay, M448 and OTA research. None contains the named H4B5 trace records.

Repository releases, Actions artifacts, relevant repository directories and accessible Library records were also checked.

## **2.4 Chain-of-custody verification**

| Artifact                | Expected SHA-256 prefix | Result                     |
| ----------------------- | ----------------------- | -------------------------- |
| H4B5 results ZIP        | `a1fb451a2699…`         | Matches evaluator metadata |
| Frozen corpus manifest  | `e961b15a9f5e…`         | Matches frozen protocol    |
| Blinded referee queue   | `9ae36f105de8…`         | Matches evaluator metadata |
| Search executable       | `094ce76acabb…`         | Director-reported only     |
| NNUE network            | `1a298aa575a0…`         | Matches evaluator metadata |
| H4B5 referee executable | `e0bf17f42d1c…`         | Matches evaluator metadata |
| H4B pilot ZIP           | `4085e43c0595…`         | Matches preregistration    |

**UNRESOLVED — Primary archive authentication.**

The original H4B5 archive, executable, network and raw referee records remain unavailable for independent byte-level verification.

## **2.5 Historical S019 evidence**

The historical S019-H summary provides important context for this investigation.

In its retrospective 61-case cohort, 305 root searches compared history and stop-counter interventions.

### **Historical S019-H changed decisions**

Recorded changes across 61 previously selected cases per arm

P0 — Original

0

R0 — Same-depth replay

9

H — History suppressed

0

B — Cadence restored

9

HB — Both controls

0

Source: S019-H-summary.json. Historical dependent cases, not fresh validation.

These results support the general proposition that selected history transformations can influence downstream search outcomes independently of the selected replay's immediate node expenditure.

They do not establish that the same downstream mechanism caused the H4B5 calibration regression.

Source: [S019-H historical evidence summary](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/evidence/S019-H-summary.json?utm_source=chatgpt.com).

# **3. Verified intervention identity**

## **3.1 Calibration root**

**TWIC1673**

Game 5676 · Ply 60

White to move, move 31.

Native decision

## **31. a4**

Intervention decision

## **31. Rxe6**

Intervention-associated candidate

## **31. f3**

```
4r1k1/1b5p/p3p1p1/1p6/8/PB6/1bP2PPP/4R1K1 w - - 0 31
```

Family identity:

```
8a16006fb1a4546a5e94c2bfb1f1095ed9540fd9713902e5b733b2378353d2ac
```

The FEN is sufficient for static chess reconstruction. It is not a substitute for the complete original move history.

## **3.2 Event identity**

| Parameter                   | Recorded value |
| --------------------------- | -------------- |
| Selector                    | GAP            |
| Action                      | C100           |
| Event                       | `e0001`        |
| Iteration                   | 12             |
| Aspiration attempt          | 16             |
| Candidate rank              | 8              |
| Root candidate              | `f2f3`         |
| Nominal child depth         | 11             |
| Reduced child depth         | 10             |
| Child start node            | 7,251          |
| Child end node              | 7,268          |
| Captured child nodes        | 17             |
| Alpha                       | −1649          |
| Original reduced return     | −1649          |
| Rejection margin            | 0              |
| Fresh TT certificate probes | 2              |
| Temporary reversible moves  | 1              |
| Planned history operations  | 4              |
| Applied operations          | 1              |
| Stop counter before/after   | 96 / 96        |

The recovered evaluator directly corroborates the ordinal, zero rejection margin, 17 captured child nodes, two probes, one temporary move and four planned operations.

The remaining event fields originate from the Director's archived reconstruction and are not independently authenticated against the native journal in this investigation.

## **3.3 Semantic decoding of the modified history address**

**VERIFIED — Native memory-coordinate interpretation.**

The exact native implementation encodes the continuation context as:

\\[ C=((2i+c)\times16+p_0)\times64+s_0 \\]

Using the recorded context \\(C=85\\):

\\[ 85=1\times64+21 \\]

This resolves to:

| Coordinate   | Interpretation                     |
| ------------ | ---------------------------------- |
| \\(i=0\\)    | Preceding move not made from check |
| \\(c=0\\)    | Noncapture-stage context           |
| \\(p_0=1\\)  | White pawn                         |
| \\(s_0=21\\) | f3                                 |
| \\(a=11\\)   | Black bishop                       |
| \\(b=58\\)   | c8                                 |

The full logical coordinate is therefore:

```
continuationHistory[0][0][1][21][11][58]
```

Decoded continuation-history relationship

**White pawn**

**Black bishop**

Shared history association

# **3579 → 4009**

This is a reinforcement of a **black bishop continuation associated with a preceding white pawn move to f3**, not a direct reinforcement of White's root move `f2f3`.

The distinction is fundamental. The cell contains neither a complete position key nor the bishop's origin square. It can be accessed elsewhere in the search tree when an equivalent context occurs.

The pinned source confirms the interpretation:

- [`search.cpp`, coordinate encoding](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L1817-L1827)
- [`types.h`, piece and square enumerations](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/types.h?utm_source=chatgpt.com#L214-L256)
- [`history.h`, continuation-history structure](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/history.h?utm_source=chatgpt.com#L143-L149)

## **3.4 Native bonus reconstruction**

The native base bonus at depth 10 is:

\\[ B\_{\mathrm{base}}=695 \\]

The continuation scaling is:

\\[ B\_{\mathrm{cont}} = \left\lfloor\frac{695\times750}{1024}\right\rfloor =509 \\]

Because the recorded history entry is positive:

\\[ B\_{\mathrm{requested}} = \left\lfloor \frac{509\times520\times103}{65536} \right\rfloor+73 \\]

\\[ B\_{\mathrm{requested}}=415+73=488 \\]

This matches the recorded requested bonus exactly.

Source: [`lobe_live_history.h`, native plan construction](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/lobe_live_history.h?utm_source=chatgpt.com#L27-L53).

## **3.5 Exact history transformation**

Native continuation-history entries have bound \\(D=30000\\).

The update operator is:

\\[ h'=h+b-\operatorname{trunc} \left(\frac{h|b|}{D}\right) \\]

Substitution gives:

\\[ h'=3579+488- \operatorname{trunc}\left( \frac{3579\times488}{30000} \right) \\]

\\[ \boxed{h'=4009} \\]

### **Intervention arithmetic**

Net mutation

# **+430**

Relative increase

# **12.01%**

**VERIFIED — Arithmetic passes the native source equation exactly.**

These are history units, not centipawns and not a direct evaluation adjustment.

Source: [`StatsEntry::operator<<`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/history.h?utm_source=chatgpt.com#L58-L83).

# **4. Chronological computational reconstruction**

## **4.1 Reconstructed search timeline**

### **Search-budget timeline**

Nominal allowance: 100,000 nodes. Checkpoints from Director's archived reconstruction.Branch separation is schematic. It does not locate the unknown first internal divergence.

| Stage            | Observation                                                 | Evidence status                       |
| ---------------- | ----------------------------------------------------------- | ------------------------------------- |
| Native prefix    | OFF, DISCOVERY and OBS reportedly reproduce native behavior | Supported by Director                 |
| Node 7,251       | Selected reduced child search begins                        | Reported                              |
| Node 7,268       | Reduced search returns at alpha                             | Reported                              |
| Node 7,268       | C100 applies one continuation-history mutation              | Arithmetic verified; runtime reported |
| After node 7,268 | Earliest consequential consumption unknown                  | Unresolved                            |
| D14              | Common reported root choice `a3a4`, −563 cp, 39,718 nodes   | Reported                              |
| D15 OFF          | `a3a4`, 81,599 nodes                                        | Reported                              |
| D15 C100         | `e1e6`, 100,100 nodes                                       | Reported                              |
| Termination      | OFF returns `a3a4`; C100 returns `e1e6`                     | Evaluator corroborated                |

## **4.2 Native behavior at the selected event**

The recorded reduced result equals alpha:

\\[ v\_{\mathrm{reduced}}=\alpha=-1649 \\]

Therefore:

\\[ g=\alpha-v\_{\mathrm{reduced}}=0 \\]

A zero-margin fail-low does not establish a false rejection. It establishes a boundary result under the particular search window and requested depth.

The H4B5 selector uses that result as an admission feature. Certification establishes that the planned native history transaction is admissible; it does not establish that applying it is beneficial.

## **4.3 Earliest observable consequential divergence**

**SUPPORTED — D15 is the first reported root-choice divergence.**

The earliest internal search decision that differed between OFF and C100 remains unknown.

The common D14 checkpoint does not establish equality of:

- Descendant search trees.
- Transposition-table contents.
- Other history entries.
- Candidate visit sequences.
- Candidate-specific node expenditure.
- Completed and interrupted search calls.

The mutation could already have influenced internal decisions before D14 without altering the reported PV or root node count.

## **4.4 Computational budget**

| Metric                             | Value         |
| ---------------------------------- | ------------- |
| Nominal allowance                  | 100,000       |
| Nodes consumed before intervention | 7,268         |
| Nominal budget consumed            | 7.268%        |
| Nominal budget remaining           | 92,732        |
| Final OFF nodes                    | 100,120       |
| Final C100 nodes                   | 100,100       |
| Final total difference             | −20 nodes     |
| D15 reported node-count difference | +18,501 nodes |

The final node difference is only 0.02% of the nominal budget.

However, the two D15 reports occur at substantially different node counts. The 18,501-node difference must not be described as computation redirected to `e1e6`. Candidate-level attribution is unavailable, and the reported checkpoints need not represent identical completion states.

# **5. OFF / OBS / C100 comparison**

The whole-root DISCOVERY arm is included separately because its role differs from event-matched OBS.

| Computational property       | OFF     | DISCOVERY                | OBS                             | C100          |
| ---------------------------- | ------- | ------------------------ | ------------------------------- | ------------- |
| Native search                | Yes     | Yes                      | Yes                             | Modified      |
| Whole-root observation       | No      | Yes                      | No                              | No            |
| Event-matched certificate    | No      | Multiple eligible events | e0001                           | e0001         |
| Mutation mask                | None    | Zero                     | Zero                            | 4             |
| Strength                     | —       | —                        | No mutation                     | 100%          |
| Selected history write       | None    | None                     | None                            | One           |
| Immediate extra search nodes | —       | —                        | Reported zero at selected event | Reported zero |
| D14 root move                | a3a4    | a3a4\*                   | a3a4\*                          | a3a4          |
| D14 nodes                    | 39,718  | 39,718\*                 | 39,718\*                        | 39,718        |
| D14 UCI score                | −563 cp | −563 cp\*                | −563 cp\*                       | −563 cp       |
| D15 root move                | a3a4    | a3a4\*                   | a3a4\*                          | e1e6          |
| D15 nodes                    | 81,599  | 81,599\*                 | 81,599\*                        | 100,100       |
| Final nodes                  | 100,120 | 100,120\*                | 100,120\*                       | 100,100       |
| Returned move                | a3a4    | a3a4\*                   | a3a4\*                          | e1e6          |

\\\* Inferred from the Director's reported exact normalized UCI and final-node parity. These are not independently extracted raw observations.

**UNRESOLVED — Full trajectory alignment.**

The original UCI and stderr logs are necessary to authenticate parity, bound qualifiers, exact PV sequences and any additional observable divergences.

Once the traces diverge, event ordinal cannot be used as the sole alignment key.

The required alignment identity is:

\\[ K=(P,R,I,A,p,D_n,D_e,W) \\]

Where \\(P\\) is position key, \\(R\\) root candidate, \\(I\\) iteration, \\(A\\) aspiration context, \\(p\\) ply, \\(D_n\\) nominal depth, \\(D_e\\) effective depth and \\(W\\) search-window context.

Repeated visits with the same key require additional call-path or visit-context disambiguation.

# **6. Candidate lifecycle reconstruction**

## **6.1 Candidate&#x20;**`f2f3`

## **31. f3**

Selected intervention context

Candidate rank

# **8**

Iteration

# **12**

Requested child depth

# **10 / 11**

Captured child nodes

# **17**

Reduced return: −1649 internal units · Zero rejection margin · Final decision did not select f3.

The native child was requested at one ply below nominal depth.

That does not establish that every descendant was searched to exactly ten plies. Internal reductions, extensions, TT cutoffs and other selective mechanisms affect actual search depth.

The distinction between requested depth and effective investigation remains unresolved without scoped runtime provenance.

## **6.2 Candidate&#x20;**`a3a4`

The native preferred move survives through the common D14 report and remains the final OFF decision.

C100 also reports this move at D14, then returns a different move.

Unknown lifecycle properties include the cumulative nodes allocated to `a3a4`, rank at later aspiration attempts, lost verification opportunities, effective descendant depths and its final candidate-specific score in the C100 search.

## **6.3 Candidate&#x20;**`e1e6`

This candidate becomes the first reported alternative root leader at D15 in the C100 arm.

It is not established whether it:

- Was ordered earlier.
- Received fewer reductions.
- Benefited from changed TT information.
- Received additional re-searches.
- Was inadequately challenged by `a3a4`.
- Became preferred through changes elsewhere in the tree.

All are possible explanations, not recovered lifecycle facts.

## **6.4 Candidate allocation matrix**

| Lifecycle metric                   | f2f3    | a3a4    | e1e6    |
| ---------------------------------- | ------- | ------- | ------- |
| Selected event rank                | 8       | Unknown | Unknown |
| Selected event nominal child depth | 11      | Unknown | Unknown |
| Selected event reduced depth       | 10      | Unknown | Unknown |
| Selected child nodes               | 17      | Unknown | Unknown |
| Cumulative candidate nodes         | Unknown | Unknown | Unknown |
| Later ordering changes             | Unknown | Unknown | Unknown |
| Pruning changes                    | Unknown | Unknown | Unknown |
| Re-search differences              | Unknown | Unknown | Unknown |
| First memory consumption           | Unknown | Unknown | Unknown |
| Native returned decision           | No      | Yes     | No      |
| C100 returned decision             | No      | No      | Yes     |

**UNRESOLVED — Resource displacement.**

The canonical CFA allocation metric requires disjoint candidate-attributed node intervals:

\\[ A(m,t)= \frac{N(m,t)} {\sum_k N(k,t)} \\]

The necessary \\(N(m,t)\\) values are absent. A numerical candidate-allocation chart would therefore manufacture evidence.

## **6.5 Additional same-family evidence recovered**

The evaluator contains results from two other selected interventions on the same calibration root.

| Selector  | Event ordinal | Returned move | D30 gap | Qualification |
| --------- | ------------- | ------------- | ------- | ------------- |
| GAP       | 1             | e1e6          | −54 cp  | Regression    |
| MemoryGap | 10            | a3a4          | 0 cp    | Unchanged     |
| RANDOM    | 14            | g2g3          | −64 cp  | Unresolved    |

### **Same-family intervention outcomes**

D30 action-minus-baseline values, cp. RANDOM's −64 cp is numerical but unqualified.

RANDOM's gap sequence is −78, −61 and −64 cp. Its range is 17 cp, exceeding the 15 cp convergence tolerance.

MemoryGap's unchanged outcome receives zero relative utility by protocol; it does not imply identical internal search trajectories.

Interestingly, the evaluator's direct GAP-minus-RANDOM comparison is:

\\[ (+9,+3,+10)\text{ cp} \\]

Its range is 7 cp, making that direct comparison qualified but nonmaterial.

**SUPPORTED — Sensitivity to event selection within this family.**

The same root produced different returned decisions under different selected intervention events. This is useful evidence against a simplistic claim that any continuation-history intervention necessarily produces the same harmful result.

It does not establish a recurring failure mechanism, and these are not independent position families.

# **7. Chess-level explanation**

## **7.1 Position characteristics**

**VERIFIED — Static board relationships from the supplied FEN.**

Black has an extra bishop. Both sides retain a rook, while White has one bishop against Black's two.

The important positional relationships are:

| Feature         | Chess significance                            |
| --------------- | --------------------------------------------- |
| White bishop b3 | Supports e6 through c4 and d5                 |
| Black rook e8   | Defends the e6 pawn                           |
| Black bishop b2 | Attacks White's a3 pawn                       |
| Black bishop b7 | Controls f3 and attacks g2 along the diagonal |
| Black pawn b5   | Restricts White's queenside pawns             |
| White pawn a3   | Can advance to a4 and attack b5               |

White is not choosing between two demonstrated winning continuations. The historical search already reports a substantially unfavorable position.

The calibration concerns minimizing the loss in decision value.

## **7.2 Meaningful move-order differences**

### **Root decision comparison**

## **31. a4**

Native OFF

## **31. Rxe6**

GAP–C100

The native `a4` immediately removes White's a3 pawn from the b2 bishop's attack, challenges b5 and preserves the possibility of the rook exchange on e6.

The intervention move `Rxe6` immediately eliminates Black's e6 pawn and initiates a possible rook liquidation, but leaves the a3 pawn on its original square.

These are concrete differences in chess resources.

## **7.3 Reported D15 principal variations**

The Director records the following PV prefixes.

**Native OFF**

Reported D15 PV

31\. a4 b4

32\. Rxe6 Rxe6

33\. Bxe6+

Queenside pawn transformation precedes rook liquidation.

**GAP–C100**

Reported D15 PV

31\. Rxe6 Rxe6

32\. Bxe6+ Kh8

33\. Bg4

Rook liquidation occurs immediately, retaining the original queenside pawn structure.

Both searches reportedly discover the tactical rook exchange on e6.

This is an important constraint on the diagnosis. The regression cannot presently be explained simply by claiming that C100 failed to discover the exchange.

## **7.4 Interactive reconstruction of the recorded PV prefixes**

OFFC100

## **Initial position**

Ply 0 of 5 · Existing recorded PV only

This viewer replays the Director's recorded move sequences. No engine search, new evaluation or continuation generation is performed.

## **7.5 Independent referee result**

Action-minus-baseline decision value

## **−54 cp**

-70 cp-65 cp-60 cp-55 cp-50 cpD26D28D30

D26

# **−69**

D28

# **−58**

D30

# **−54**

Gap range

**15 cp / 15 cp permitted**

Passes the frozen convergence tolerance exactly at its boundary.

The qualification calculation is:

\\[ \max(-69,-58,-54) - \min(-69,-58,-54)=15 \\]

The preregistered material threshold is 25 cp and the major threshold is 75 cp.

Since:

\\[ 25\leq54<75 \\]

the case is a **material regression**, not a major regression, under the frozen criteria.

**VERIFIED — Qualification arithmetic from the recovered evaluator.**

**UNRESOLVED — Independent verification of the original raw successor scores, bounds and decisive referee continuations.**

The apparent chess advantage of preserving the queenside move order is a credible hypothesis. Without the referee PVs, it cannot be established as the cause of the measured 54 cp difference.

# **8. CFA failure classification**

The complete canonical nine-class taxonomy is applied below.

| Code    | Failure class              | Disposition                      |
| ------- | -------------------------- | -------------------------------- |
| CFA-F01 | Late candidate discovery   | Hypothesis                       |
| CFA-F02 | Excessive search reduction | Hypothesis                       |
| CFA-F03 | Premature pruning          | Hypothesis                       |
| CFA-F04 | Convergence instability    | Unresolved                       |
| CFA-F05 | Resource misallocation     | Hypothesis                       |
| CFA-F06 | Evaluation deficiency      | Not established                  |
| CFA-F07 | Horizon limitation         | Not established                  |
| CFA-F08 | Memory interference        | Candidate upstream mechanism     |
| CFA-F09 | Incomplete explanation     | Supported primary classification |

## **8.1 Primary classification: CFA-F09**

**SUPPORTED.**

The source identifies possible downstream consumers of the modified cell. The evaluator confirms a material decision regression. Neither provides the runtime link demonstrating which particular consumption changed the search.

F09 is therefore the scientifically defensible primary classification.

## **8.2 Candidate upstream classification: CFA-F08**

**HYPOTHESIS.**

The modified history cell is consumed by native mechanisms associated with quiet move ordering, quiet pruning, late move reductions and subsequent history updates. The Native Engine Engineer additionally identifies noncapturing evasion-ordering pathways.

These source-level dependencies establish mechanism feasibility.

They do not establish runtime activation in this particular calibration case.

## **8.3 Causal confidence level**

C0

No supported diagnosis

C1

Suspicious computational signature

Provisional mechanism-specific ceiling

C2

Signature and chess explanation

C3

Specific causal-event counterfactual

C4

Qualified equal-budget recovery

C5

Independent recurrence

I assign a provisional **C1 ceiling for the proposed internal failure mechanism**.

This is distinct from the historical experimental evidence that applying C100 changed the final decision. A harmful intervention is not a C4 corrective recovery, even if its decision-level effect is established.

# **9. Competing hypotheses and falsification requirements**

No numerical probabilities are assigned. The evidence is insufficient for calibrated relative likelihoods.

| Hypothesis                                    | Required confirming evidence                                                       | Evidence against explanation                                      |
| --------------------------------------------- | ---------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| H1: Changed quiet ordering                    | First watched-cell read changes candidate rank or ordering stage                   | Identical ordering despite changed value                          |
| H2: Changed LMR depth                         | Matched event produces a different requested reduction                             | Same effective reduction and re-search route                      |
| H3: Changed pruning                           | Modified history crosses an actual pruning threshold                               | Same pruning decision                                             |
| H4: Subsequent memory propagation             | Later update transforms the modified cell or propagates a consequential difference | Cell difference disappears before consequential use               |
| H5: Candidate resource displacement           | Disjoint node intervals demonstrate changed allocation                             | Comparable candidate allocation without the proposed displacement |
| H6: Indirect TT divergence                    | A history-mediated search difference changes relevant TT information               | TT difference not linked to the proposed causal path              |
| H7: Instrumentation or provenance discrepancy | Raw logs reveal failed OFF/OBS parity or mismatched configuration                  | Authenticated raw parity and identical pre-intervention identity  |

These hypotheses are not mutually exclusive. For example, H1 could cause H6, which could then produce H5.

The investigation must distinguish the initiating mechanism from propagated consequences.

## **9.1 Critical causal distinction**

The following statement is presently supported:

\\[ do(H=4009)\\;\longrightarrow\\; \text{reported changed final decision} \\]

The following stronger statement is not yet established:

\\[ do(H=4009) \longrightarrow \text{specific ordering/reduction change} \longrightarrow \text{missed chess resource} \longrightarrow -54\text{ cp} \\]

The missing intermediate variables are the actual subject of this autopsy.

# **10. Missing evidence register**

## **10.1 Primary H4B5 result archive**

The exact original archive required is:

`S019-SCR-h4b5-results.zip`

Previously recorded local directory:

```
S019-h4b5-results-20261203-090623/
```

Expected SHA-256:

```
a1fb451a2699a98fd045cee7a85eb8c57315beafd7f8b46434d221636d9ba9d5
```

The minimum required archive members are:

### **Evidence acquisition checklist**

Check off records as they become available.

0 of 16 recovered in checklist

&#x20;Copy missing

manifest.json

protocol.json

positions.jsonl — development case

corpus-manifest.json

selection.json

h4b-060-18-trials.json

h4b-060-18-OFF.uci.txt

h4b-060-18-OFF.stderr.txt

h4b-060-18-DISCOVERY.uci.txt

h4b-060-18-DISCOVERY.stderr.txt

h4b-060-18-e0001-OBS.uci.txt

h4b-060-18-e0001-OBS.stderr.txt

h4b-060-18-e0001-C100.uci.txt

h4b-060-18-e0001-C100.stderr.txt

blind-referee-queue.json

referee-mapping.json

These filenames were verified against the pinned runner and audit implementation rather than invented from naming conventions.

## **10.2 Original referee archive**

The previously recorded filename is:

```
S019-h4b5-referee-20261203-100210-referee-results.zip
```

The original archive SHA-256 was not recovered.

The required members are:

| Member                     | Purpose                                |
| -------------------------- | -------------------------------------- |
| `manifest.json`            | Completion and task accounting         |
| `protocol.json`            | Referee configuration and asset hashes |
| `blind-referee-queue.json` | Deterministic task identities          |
| `grades/<task-id>.json`    | Original parsed checkpoint values      |
| `raw/<task-id>.uci.txt`    | Raw bounds, scores and PVs             |
| `raw/<task-id>.stderr.txt` | Runtime diagnostics                    |

Expected blinded queue hash:

```
9ae36f105de8a448376516349aa7bc99786cbb40c74db1b7c6418cc3692b6676
```

The specific task IDs cannot be reconstructed from the supplied FEN alone.

The pinned queue builder derives each task identity by hashing the canonical serialization of the complete position history and candidate move:

\\[ ID_m=\operatorname{SHA256} (\operatorname{canonical}(\text{row},m)) \\]

The history-bearing row includes `root_fen`, `history` and `fen`.

Source: [`h4b_protocol.py`, referee_queue](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/h4b_protocol.py?utm_source=chatgpt.com#L108-L122).

## **10.3 Evaluator records**

| Artifact              | Status         |
| --------------------- | -------------- |
| `report.json`         | Recovered      |
| `opportunities.jsonl` | Still required |

The opportunity file would help recover selected and surrounding event identities without immediately requiring engine execution.

It may not contain sufficiently detailed descendant-level history consumption to resolve the internal mechanism.

## **10.4 Frozen corpus records**

Required: the original frozen corpus manifest and development-only full-history record for `h4b-060-18`.

Expected manifest SHA-256:

```
e961b15a9f5eaec557b8609a37999df6fa28349f68df4a56e8e2d11be4d33575
```

The calibration record must include its original `root_fen`, complete `history`, resulting `fen`, family identifier and partition identity.

There is no scientific requirement to inspect the sealed validation or holdout position contents for this work order.

# **11. Smallest additional observation needed**

## **11.1 Priority zero — Recover existing evidence**

The smallest immediate action is not another engine search.

It is recovery of the two original result and referee archives, together with the remaining evaluator output.

These records could resolve substantial portions of the investigation without any new computational expenditure.

In particular, the referee archive could establish whether the critical chess difference is queenside pawn structure, rook-exchange move order, a tactical resource or something else.

## **11.2 Conditional targeted observation**

If the archived telemetry cannot establish the first consequential consumption, the smallest useful additional observation is a **case-local passive watch of the single modified continuation-history cell**.

This proposal is conditional on Research Director review and explicit Principal Investigator authorization.

### **Minimal observation architecture**

**Watch one memory address**

H[0][0][1][21][11][58]

**Read**

Value, position, consumer, candidate

**Write**

Before, after, bonus, update identity

**Actual search decision**

Order · Prune · Reduce · Re-search · Cutoff

**Disjoint candidate node attribution**

Identify computational consequences without double counting.

The observer must record the consumed value and the actual decision resulting from its consumption. Merely logging that the cell was read would not establish causality.

For example, a history value increasing by 430 units is irrelevant to a particular reduction if both values produce the same integer reduction and control-flow decision.

## **11.3 Proposed observation schema**

```
{
  "position_key": "<actual runtime key>",
  "root_move": "<actual root candidate>",
  "current_move": "<actual candidate>",
  "iteration": "<observed>",
  "aspiration_attempt": "<observed>",
  "ply": "<observed>",
  "nominal_depth": "<observed>",
  "effective_depth": "<observed>",
  "history_address": [0, 0, 1, 21, 11, 58],
  "access": "read_or_write",
  "value_before": "<observed>",
  "value_after": "<observed if applicable>",
  "consumer": "<native source location>",
  "decision": "<actual branch outcome>",
  "nodes_before": "<observed>",
  "nodes_after": "<observed>"
}
```

This is a proposed observation schema, not recovered telemetry or an implementation.

The canonical observer invariants must be preserved: no added searches, TT probes, history mutations or position modifications; explicit overflow failure; and exact observational parity.

No additional search is authorized by this report.

# **12. Recommendation to the Research Director**

## **12.1 H4B5 policy decision**

**VERIFIED — The recovered evaluator fails the frozen advancement criteria.**

| Criterion                        | Required | Recovered result | Gate |
| -------------------------------- | -------- | ---------------- | ---- |
| Qualified gain over all families | ≥ +2 cp  | −1.125 cp        | Fail |
| Risk-adjusted mean               | ≥ +2 cp  | −4.25 cp         | Fail |
| Material improvement families    | ≥ 3      | 0                | Fail |
| Material regressions             | ≤ 1      | 1                | Pass |
| Major regressions                | 0        | 0                | Pass |
| Improvement/regression ratio     | ≥ 2      | 0                | Fail |
| GAP advantage over RANDOM        | ≥ +1 cp  | −0.417 cp        | Fail |
| Material direct wins             | ≥ 2      | 0                | Fail |

### **Preregistered advancement result**

Criteria satisfied

## **2 / 8**

Criteria failed

## **6 / 8**

Evaluator decision: `do_not_advance_GAP`

The original policy decision should remain closed. Recovery of a mechanism explaining its failure would not retroactively convert the failed policy into a successful one.

## **12.2 CFA-I closure recommendation**

| Scientific requirement             | Disposition                                                              |
| ---------------------------------- | ------------------------------------------------------------------------ |
| Exact intervention identity        | Numerically and semantically established; runtime authentication pending |
| Earliest consequential divergence  | D15 reported root divergence; internal event unresolved                  |
| Downstream computational mechanism | Unresolved                                                               |
| Chess explanation                  | Static differences established; decisive explanation unresolved          |
| Missing evidence identification    | Complete for currently identified records                                |
| Predictor authorization            | Not justified                                                            |
| Native architecture progression    | Not justified                                                            |

I recommend accepting this report as the **current evidence-limited CFA-I autopsy**, while retaining a narrowly scoped open evidence-recovery item.

The Director should incorporate the newly recovered evaluator into the evidence register. The archive-based mechanism claim must remain unresolved until the original raw evidence is authenticated or an explicitly authorized observation supplies the missing causal link.

## **12.3 Progression to CFA-II**

The nine OTA CORE roots remain a separate scientific population.

The OTA Stage 2A documentation establishes that its D30 analyses used isolated FENs, not the full-history successor methodology used by H4B5. Arena losses similarly do not establish native search deficiencies.

Neither population may be merged with this intervention-induced regression to manufacture independent recurrence.

The Director may proceed with separately authorized offline evidence acquisition for CFA-II, without treating this calibration as a qualifying native failure.

## **12.4 Final research expenditure**

New engine searches

# **0**

New deep referee searches

# **0**

Native source modifications

# **0**

Repository writes

# **0**

## **Final scientific assessment**

The most significant technical finding is the precise interpretation of the intervention.

**The modified memory entry was not directly associated with either final competing root decision.**

It encoded a white-pawn-to-f3 and black-bishop-to-c8 continuation relationship. Because this history structure is shared across applicable search contexts, the intervention may have influenced computation beyond the subtree in which it originated.

That is a concrete and falsifiable research direction.

Nevertheless, the available evidence cannot tell us which subsequent access caused the regression, which search decision changed first, which candidate lost computational resources or which decisive chess continuation was missed.

### **Outstanding blockers**

The original H4B5 result ZIP and referee ZIP were located by previously recorded filenames but not recovered as accessible bytes. Consequently, archive authentication, complete event alignment, candidate lifecycle reconstruction and raw referee PV verification remain incomplete.

My principal methodological decisions were to classify the mechanism primarily under CFA-F09, retain CFA-F08 as a hypothesis, and treat the same-family MemoryGap and RANDOM results as diagnostic comparisons rather than independent recurrence evidence.

**The negative policy result is established at the evaluator level. The internal causal mechanism remains unresolved.**

That distinction is the scientific foundation on which CFA should proceed.

**Submitted to the Research Director — CFA-I-001, Computational Archaeologist.**
