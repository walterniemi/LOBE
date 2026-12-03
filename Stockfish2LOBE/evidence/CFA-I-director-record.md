# CFA director’s decision record · 2026-12-03

**H4B5 is scientifically closed for the preregistered GAP–C100 policy.** Its fixed-node utility and selector gates failed. **CFA-I has an archive-based autopsy with an unresolved internal mechanism.** No native deficiency, architecture, predictor, or new search is authorized by this record.

## Evidence and acceptance

Canonical specification: [main/spec.md at d4ff8ff](https://github.com/walterniemi/LOBE/blob/d4ff8ff3acd902837a315f25d81b5b5842847e24/spec.md). Protocol: [preregistered criteria](S019-H4B5-preregistered-criteria.json) and [runner instructions](../experiments/S019-SCR/RUN_H4B5.md) at runner commit `153b4f05fc3c49d34a55e558fe216901e452010f`. Native source: `922bbe7f71765180e4d1271345c9311cb4dc7bcf`. Earlier S019 experiments established that selected history transformations could reproduce search changes. H4B5 tested whether a frozen selector could direct one continuation-history update usefully at 100,000 nominal nodes, one thread and 32 MiB hash.

| Primary GAP–C100 criterion | Frozen threshold | Result |
|---|---:|---:|
| Qualified gain divided by all families | ≥ +2 cp | −1.125 cp |
| Risk-adjusted mean | ≥ +2 cp | −4.25 cp |
| Families with material improvement | ≥ 3 | 0 |
| Material regressions | ≤ 1 | 1 |
| Major regressions | 0 | 0 |
| Improvements per regression | ≥ 2 | 0 |
| GAP risk advantage over RANDOM, all 48 | ≥ +1 cp | −0.417 cp |
| Material direct wins on distinct matched events | ≥ 2 | 0 |

48 development families, following the separate 24-family pilot. GAP acted in 32 and changed five final decisions. Two changed decisions were unresolved and incurred the preregistered −75 cp risk charge each. Distinct matched RANDOM subgroup: 16 families, GAP risk advantage −1.25 cp. The full study recorded 13,583 observations, 593 actionable opportunities, 61 distinct C100 interventions, 11 distinct changed interventions and 10 distinct family/alternative pairs. Overlapping selectors can count the same action. The manifest records 218 independent searches, 0 validation searches and 0 holdout searches. Equal-time utility and CPU cycles per decision have yet to be measured.

## Annotated autopsy · h4b-060-18

TWIC1673 game 5676, ply 60, family `8a16006fb1a4546a5e94c2bfb1f1095ed9540fd9713902e5b733b2378353d2ac`. The experiment used the archived move history. Root FEN for identification: `4r1k1/1b5p/p3p1p1/1p6/8/PB6/1bP2PPP/4R1K1 w - - 0 31`.

1. OFF, whole-root DISCOVERY and event-matched OBS agree on normalized UCI output and final nodes. OBS reconstructs the plan at mask zero. GAP selects the event, C100 executes the continuation-only mask.
2. At e0001, iteration 12, aspiration attempt 16, candidate 8 was f2f3, nominal child depth 11, reduced depth 10. The reduced result equalled alpha at −1649 internal units. The child spanned nodes 7,251–7,268. The fresh TT certificate used two probes and a reversible move. The four-entry plan produced one applied mutation: sequence 2, table 3, context 85, a=11, b=58, 3579 → 4009 from a requested bonus of 488. Immediate nodes stayed at 7,268 and stop counter at 96.
3. The last common reported checkpoint was D14, 39,718 nodes, a3a4, −563 cp. D15 is the first visible root-choice divergence. OFF reported a3a4 at 81,599 nodes and finished with a3a4 at 100,120. C100 reported e1e6 at 100,100 and returned that move. These are reported checkpoints and native cap overshoots. A common root PV through D14 permits earlier unobserved internal divergence.
4. The D15 OFF line begins a3a4 b5b4 e1e6 e8e6 b3e6. The C100 line begins e1e6 e8e6 b3e6 g8h8 e6g4. Both lines reach the rook exchange on e6. The move-order difference is visible on the board; its causal contribution to the referee gap is unresolved. Native UCI scores and referee successor gaps are different quantities.
5. The evaluator reports action-minus-OFF gaps of −69, −58 and −54 cp at D26/28/30. Drift is 15 cp, exactly within tolerance. This qualifies as a material regression. The first changed consumption decision, candidate-specific allocation displacement and decisive referee continuation remain unresolved. Candidate mechanisms include changed quiet ordering, pruning, reduction or a later history update. Source feasibility alone cannot distinguish them.

## Chain of custody

| Evidence | Identity / scope |
|---|---|
| S019-SCR-h4b5-results.zip | SHA-256 a1fb451a2699a98fd045cee7a85eb8c57315beafd7f8b46434d221636d9ba9d5 |
| Frozen corpus manifest | e961b15a9f5eaec557b8609a37999df6fa28349f68df4a56e8e2d11be4d33575 |
| Search executable / NNUE, as recorded | 094ce76acabb7cbe8c89d3f3892cef5aded3675269951df434de12533be7a179 / 1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2 |
| Evaluator | report.json, schema h4b5-evaluation-v1. Blinded queue SHA-256 9ae36f105de8a448376516349aa7bc99786cbb40c74db1b7c6418cc3692b6676 |
| Referee | H4-B pilot executable e0bf17f42d1cba23c17b514c27dff36bc5303174e149facf1774d769828ee63a per report. Same NNUE, one thread, 512 MiB, MultiPV 1, tablebases disabled. |
| Primary trace members | manifest.json, h4b-060-18-trials.json, h4b-060-18-OFF.uci.txt, h4b-060-18-e0001-OBS.uci.txt, h4b-060-18-e0001-C100.uci.txt and h4b-060-18-e0001-C100.stderr.txt |
| Limitation | The evaluator reports grading complete. The auditor independently checked the result arithmetic and protocol. Raw H4B5 referee successor logs were unavailable for independent checkpoint/PV verification. Earlier S019-F and pilot referee archives refer to different tasks. |

## Duties and integration

| Owner | Current assignment and interface |
|---|---|
| Computational Archaeologist | Own the development-case reconstruction. Supply archive hash/member, family, selector, event identity, units, observed checkpoints and missing links. Mark hypotheses explicitly. |
| Native Engine Engineer | Own the static map against the native pin. Distinguish possible readers from demonstrated consumers. Any future patch uses an isolated branch from the pinned engine, with explicit base compatibility. |
| Independent Auditor | Check preregistration, independent denominators, deduplication, witness hashes, partition use and provenance. Record exceptions independently of the engineer's interpretation. |
| Research Director | Own this decision record on research/cfa-director. Resolve conflicting claims against the pinned source and raw evidence, retain unresolved discrepancies, and review changes before integration. main owns the canonical spec. Stockfish2LOBE is the experimental lineage. |

If original H4B5 referee successor logs become available, associate them by queue hash and blinded task ID and recover their PVs offline. For an internal mechanism, the smallest pending proposal is a case-local passive watch for consumption or overwrite of the certified cell, with actual branch/order/depth outcome and disjoint root-candidate node intervals. Align paths by search context after divergence. Require observational parity and explicit overflow failure. The PI controls any replay expenditure. The four-search CFA-I ceiling is a proposal, with zero searches spent this session.

## Master progression

1. CFA-I: accept the negative policy decision and the documented limits of the archive-based calibration. Reopen a causal claim only with evidence for the missing link.
2. CFA-II: nine original OTA CORE roots and twelve matched successful-control families. Require exact history, historical engine and network, budget, options and reproduced native 100K choice. Exact non-mate D26/28/30 successor gaps must have D30 loss ≥25 cp and drift ≤15 cp. Disposition every root. Isolated-FEN OTA Stage 2A or Arena game loss supplies discovery context only. Historical budgets and modified engines require separate attribution. Arena expansion of up to twelve families needs a separate decision.
3. CFA-III: require recurrence across independent families and a bounded OFF/SHAM/CORRECT comparison with the same total budget. The specification proposes C4 equal-budget recovery in at least three independent families before predictor work. This calibration contributes zero families toward that gate.
4. Thereafter preserve the proposed independent cohorts of 24 for shadow development, 48 for frozen 100K validation and a separate 48 for ARM64 200 ms validation. Their sizes are design reservations. Future admission and utility thresholds are in spec.md §§30, 34 and 37. Maintain the original H4B5 validation 24 and holdout 24 sealed. Tournament entry depends on independent fixed-node and equal-time utility. No stage budget is a standing compute authorization.
