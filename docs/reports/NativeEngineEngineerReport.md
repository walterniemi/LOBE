# **CFA-I-002 — Native Dependency Map and Minimal Observability Proposal**

> **Revision II — December 3, 2026:** Primary case archives recovered and independently inspected. The source map remains valid. §20 records new authenticated evidence, tighter diagnostic requirements and the updated gate disposition. No native implementation or execution authorized.

**LOBE · Computational Failure Archaeology**

Native Engine Engineering Report | December 3, 2026\
Submitted to: Research Director\
Calibration case: `h4b-060-18`\
Investigation authority: Static source inspection and offline evidence review only

Native arithmetic verified

Internal causality unresolved

Certified history mutation

# **+430**

Native history units

Qualified decision regression

# **−54 cp**

Archived D30 referee result

New native searches executed

# **0**

Repository modifications

# **0**

**Engineering disposition:** A narrowly scoped continuation-history observer is scientifically justified if the original archives cannot provide the missing evidence. No search-policy modification is justified.

## **1. Executive finding**

The intervention in `h4b-060-18` is more specific than a general reinforcement of the root candidate `f2f3`.

It modifies a shared continuation-history entry representing the relationship between:

- A preceding **white pawn move to f3**.
- A subsequent **black bishop move to c8**.
- A preceding move context classified as neither an evasion nor a capture.

This coordinate has been decoded against the exact pinned native source.

The native engine can subsequently consume the modified entry through four distinct mechanisms:

| Mechanism                               | Source-level finding       |
| --------------------------------------- | -------------------------- |
| Quiet move ordering                     | Direct dependency verified |
| Quiet-move pruning                      | Direct dependency verified |
| Late move reductions                    | Direct dependency verified |
| Subsequent continuation-history updates | Direct dependency verified |

A fifth pathway exists through noncapturing evasion ordering, including applicable quiescence-search positions.

The intervention does not directly modify the evaluation function, root score, search depth, principal variation or transposition-table entry. However, it changes an input used by native search heuristics that can indirectly alter all of these outcomes except the evaluation function itself.

**The most important finding is that the modified memory is not exclusive to the&#x20;**`f2f3`**&#x20;root subtree.** It can be consumed elsewhere whenever the same continuation context recurs. That means the resulting computational displacement could extend to `a3a4`, `e1e6` or other root candidates.

The source establishes plausible mechanisms, but it does not establish which mechanism actually caused the regression.

Current causal reconstruction

**Certified C100 intervention**

Node 7,268 · 3579 → 4009

**First consequential consumption**

Unresolved runtime event

Move ordering

Possible pathway

Depth allocation

Possible pathway

Pruning decisions

Possible pathway

History propagation

Possible pathway

**Search-resource displacement**

Not yet reconstructed

**Observed final decision regression**

a3a4 → e1e6

# **−54 cp**

The investigation remains classified as **candidate CFA-F08 — memory interference**, with possible secondary manifestations of CFA-F01, F02, F03 and F05.

It is not evidence of an intrinsic Stockfish deficiency and contributes zero qualifying families toward the future C4 recovery gate.

## **2. Verified source identities**

### **2.1 Governing documents**

The investigation used the canonical CFA specification, the S019 specification through Increment X, the H4A1/H4A2/H4B/H4B5 runner documentation, the native research charter, experimental protocol and existing director records.

| Governing document                                                                                                                                                         | Verified Git blob SHA prefix |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| [CFA specification — main/spec.md](https://github.com/walterniemi/LOBE/blob/main/docs/reports/spec.md?utm_source=chatgpt.com)                                                           | `49dc3e7eaa9a`               |
| [CFA research register](https://github.com/walterniemi/LOBE/blob/main/docs/reports/CFA.md?utm_source=chatgpt.com)                                                                       | `7d95eb8a4dc2`               |
| [CFA-I director record](https://github.com/walterniemi/LOBE/blob/research/cfa-director/Stockfish2LOBE/evidence/CFA-I-director-record.md?utm_source=chatgpt.com)            | `2abfb8c5280a`               |
| [S019 specification](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/SPEC.md?utm_source=chatgpt.com) | `f4d53be4d7b3`               |
| [Native research charter](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/CHARTER.md?utm_source=chatgpt.com)                                        | `7c0381df5ee92`              |
| [Experimental protocol](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/EXPERIMENT_PROTOCOL.md?utm_source=chatgpt.com)                              | `f0ec272eab3f`               |
| [H4A1](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/experiments/S019-SCR/RUN_H4A.md?utm_source=chatgpt.com)                                      | `51ebac4faacd`               |
| [H4A2](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/experiments/S019-SCR/RUN_H4A2.md?utm_source=chatgpt.com)                                     | `baea7971372c`               |
| [H4B](https://github.com/walterniemi/LOBE/blob/Stockfish2LOBE/Stockfish2LOBE/experiments/S019-SCR/RUN_H4B.md?utm_source=chatgpt.com)                                       | `c76666b2c76f`               |
| [H4B5](https://github.com/walterniemi/LOBE/blob/153b4f05fc3c49d34a55e558fe216901e452010f/Stockfish2LOBE/experiments/S019-SCR/RUN_H4B5.md?utm_source=chatgpt.com)           | `151c2a8f5f59`               |

### **2.2 Native source versus experimental runner**

The distinction between these two commits is essential.

Verified H4B5 native source commit

922bbe7f71765180e4d1271345c9311cb4dc7bcf

&#x20;Copy native commit

H4B5 experimental runner commit

153b4f05fc3c49d34a55e558fe216901e452010f

&#x20;Copy runner commit

H4B5 explicitly builds the pinned H4B native engine without introducing new C++ modifications. Therefore, all native line references in this report refer to `922bbe7`, not the later runner commit.

The inspected native files reside under `Stockfish2LOBE/engine/src/`.

| Native source                  | Verified Git blob SHA prefix |
| ------------------------------ | ---------------------------- |
| `search.cpp`                   | `480e49842acb`               |
| `search.h`                     | `26085048a0c6`               |
| `history.h`                    | `9996223b7e13`               |
| `types.h`                      | `f51bdb89f5116`              |
| `movepick.cpp`                 | `b97508a1b33f`               |
| `movepick.h`                   | `34c9fb30ecc91`              |
| `lobe_replay.h`                | `440c49856773`               |
| `lobe_history_ablation.h`      | `4d63f629ff9e`               |
| `lobe_history_reinforcement.h` | `00123da81df1`               |
| `lobe_live_history.h`          | `58be3a93691c`               |
| `lobe_updated_evidence.h`      | `d62d802349ed`               |
| `lobe_h4_observatory.h`        | `41fe34630d2f`               |
| `lobe_decision_trace.h`        | `62a964319235`               |

### **2.3 Archived runtime provenance**

The director record identifies the following SHA-256 values:

| Artifact               | Recorded SHA-256                                                   |
| ---------------------- | ------------------------------------------------------------------ |
| H4B5 result archive    | `a1fb451a2699a98fd045cee7a85eb8c57315beafd7f8b46434d221636d9ba9d5` |
| Search executable      | `094ce76acabb7cbe8c89d3f3892cef5aded3675269951df434de12533be7a179` |
| NNUE network           | `1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2` |
| Frozen corpus manifest | `e961b15a9f5eaec557b8609a37999df6fa28349f68df4a56e8e2d11be4d33575` |

**Revision II evidence status:** The original results ZIP and referee ZIP have now been recovered from main and independently hashed; case-specific native journals, normalized UCI traces and three referee successor logs were inspected. The results ZIP and archived corpus manifest match their frozen SHA-256 identities. Executable and NNUE hashes remain recorded manifest identities, not independently hashed executable/network bytes. See §20 for the primary-evidence supplement.

# **Task A — Native source dependency map**

## **3. Native intervention arithmetic**

### **3.1 Calibration event**

| Parameter                             | Recorded value     |
| ------------------------------------- | ------------------ |
| Iteration                             | 12                 |
| Aspiration attempt                    | 16                 |
| Root candidate                        | `f2f3`             |
| Candidate rank                        | 8                  |
| Nominal child depth                   | 11                 |
| Reduced child depth                   | 10                 |
| Alpha                                 | −1649 native units |
| Returned root value                   | −1649 native units |
| Rejection margin                      | 0                  |
| Original child start                  | 7,251 nodes        |
| Original child end                    | 7,268 nodes        |
| Original child cost                   | 17 nodes           |
| Transaction sequence                  | 2                  |
| Table                                 | 3                  |
| Context                               | 85                 |
| Coordinate a                          | 11                 |
| Coordinate b                          | 58                 |
| Stop counter before/after transaction | 96 / 96            |

The original reduced search consumed 17 nodes. The subsequent intentional history transaction consumed zero additional search nodes.

These are separate computational events.

### **3.2 Continuation-history table structure**

The native definitions are in [`history.h`, lines 91–149 and 204–222](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/history.h?utm_source=chatgpt.com#L91-L149).

The relevant structure is:

```
using PieceToHistory =
    AtomicStats<i16, 30000, PIECE_NB, SQUARE_NB>;

using ContinuationHistory =
    MultiArray<PieceToHistory, PIECE_NB, SQUARE_NB>;

struct ContinuationHistoryBlock {
    ContinuationHistory table[2][2];
};
```

The complete logical address is:

\\[ H[i][c][p_0][s_0][p_1][s_1] \\]

Where:

| Index     | Interpretation                                 |
| --------- | ---------------------------------------------- |
| \\(i\\)   | Whether the preceding move originated in check |
| \\(c\\)   | Preceding move's capture-stage classification  |
| \\(p_0\\) | Preceding moved piece                          |
| \\(s_0\\) | Preceding destination square                   |
| \\(p_1\\) | Candidate moved piece                          |
| \\(s_1\\) | Candidate destination square                   |

The table has \\(2\times2\times16\times64\times16\times64\\) logical entries.

Logical history entries

# **4,194,304**

Raw 16-bit storage

# **8 MiB**

The storage estimate excludes any implementation-specific alignment or allocator overhead. The history entries use relaxed atomic storage and are shared within the relevant NUMA history block.

### **3.3 Coordinate decoding**

The exact encoding is implemented in [`search.cpp`, lines 1817–1827](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L1817-L1827):

\\[ C=((2i+c)\times16+p_0)\times64+s_0 \\]

For \\(C=85\\):

\\[ \begin{aligned} i&=0\\\ c&=0\\\ p_0&=\lfloor85/64\rfloor=1\\\ s_0&=85\bmod64=21 \end{aligned} \\]

The piece and square enumerations in [`types.h`, lines 214–218 and 244–256](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/types.h?utm_source=chatgpt.com#L214-L256) establish:

| Encoded value        | Native identity |
| -------------------- | --------------- |
| Previous piece = 1   | `W_PAWN`        |
| Previous square = 21 | `SQ_F3`         |
| Current piece = 11   | `B_BISHOP`      |
| Current square = 58  | `SQ_C8`         |

### **Certified continuation coordinate**

**White pawn → f3**

Preceding move context

**Black bishop → c8**

Candidate move coordinate

continuationHistory[0][0][1][21][11][58]

The director's recorded root FEN includes a black bishop on b7. In the immediate child position following `f2f3`, this is consistent with the cached quiet reply `b7c8`.

The history cell does not encode the bishop's origin square or a complete position key. Revision II confirms the cached move independently from the raw certificate: `tt_move=3194 = 49*64+58`, i.e. b7c8. See §20.

### **3.4 Requested bonus derivation**

The bonus of 488 is not an arbitrary externally supplied value.

[`lobe_live_history.h`, lines 27–53](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/lobe_live_history.h?utm_source=chatgpt.com#L27-L53) reconstructs the native bonus from the certified depth and existing history value.

At depth 10:

\\[ B\_{\mathrm{base}}=\min(112\times10,695)=695 \\]

The quiet-history continuation scaling is:

\\[ B\_{\mathrm{cont}}= \operatorname{trunc}\left(\frac{695\times750}{1024}\right) =509 \\]

The first-lag weight is 520. Since the original entry is positive, the consistency multiplier is 103.

\\[ B\_{\mathrm{requested}}= \operatorname{trunc}\left( \frac{509\times520\times103}{65536} \right)+73 \\]

\\[ B\_{\mathrm{requested}}=415+73=\boxed{488} \\]

C100 uses 100% of this requested bonus.

### **3.5 Exact native update**

[`history.h`, lines 58–83](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/history.h?utm_source=chatgpt.com#L58-L83) implements the native saturating history transformation through `StatsEntry::operator<<`.

Let \\(h\\) be the current value, \\(b\\) the requested bonus and \\(D=30000\\).

\\[ c=\operatorname{clamp}(b,-D,D) \\]

\\[ h'=h+c-\operatorname{trunc} \left(\frac{h|c|}{D}\right) \\]

The arithmetic uses C++ integer division, truncating toward zero.

For the recorded intervention:

\\[ 3579\times488=1,746,552 \\]

\\[ \operatorname{trunc} \left(\frac{1,746,552}{30,000}\right)=58 \\]

\\[ h'=3579+488-58 \\]

\\[ \boxed{h'=4009} \\]

### **Native intervention arithmetic**

Original value

## **3579**

Requested bonus

## **+488**

Native damping

## **−58**

Final value

## **4009**

Actual increase

# **+430**

Relative increase

# **12.01%**

**Arithmetic verdict: PASS.** The recorded coordinate, requested bonus, bounded transformation and resulting value are consistent with the pinned native implementation.

For further inspection, the following calculator reproduces the integer update equation without executing the engine.

### **Continuation-history arithmetic inspector**

Equation-only diagnostic. No engine execution or policy simulation.Original entry

Requested bonus

**488**

Damping term

## **58**

New value

## **4009**

Net mutation

## **+430**

Restore certified case

## **4. Admission, certification and transaction dependency map**

The intervention passes through several distinct stages. H4B5 selection is principally an offline scheduling procedure; it is not a newly implemented live prediction policy.

### **4.1 Source map**

| Stage                   | Source and lines                     | Responsibility                        |
| ----------------------- | ------------------------------------ | ------------------------------------- |
| Discovery eligibility   | `lobe_h4_observatory.h:11–23`        | Root LMR candidate and reserve guards |
| Original search capture | `search.cpp:1593–1646`               | Scoped original child provenance      |
| Post-search admission   | `search.cpp:1649–1663`               | Completed nondecisive fail-low        |
| Offline H4B5 selection  | `h4b5_protocol.py:52–79`             | First eligible GAP opportunity        |
| Exact event selector    | `h4b_protocol.py:87–89`              | Constructs action-8 selector          |
| Native selector         | `lobe_replay.h:11–47`                | Exact pre/post event identity         |
| Cached certificate      | `lobe_live_history.h:60–75`          | H4A1 TT-return route                  |
| Fresh certificate       | `search.cpp:1727–1798`               | H4A2 full-search route                |
| Evidence validation     | `lobe_updated_evidence.h:15–29`      | Primary and successor TT guards       |
| Coordinate resolution   | `search.cpp:1801–1837`               | Resolve actual history address        |
| Plan construction       | `lobe_live_history.h:27–53`          | Reconstruct native bonuses            |
| Native transaction      | `search.cpp:1842–1886`               | Access, preflight and apply           |
| Transaction validation  | `lobe_history_reinforcement.h:41–58` | Validate entire plan before writes    |
| Native entry mutation   | `history.h:73–81`                    | Bounded integer transformation        |
| Offline action audit    | `h4b_protocol.py:91–106`             | Reconcile evidence and mutations      |

Python references above are against the H4B5 runner commit. C++ references are against the native pin.

### **4.2 Admission requirements**

The H4B discovery observer admits only root candidates satisfying conditions including:

- Iteration at least 6.
- Candidate rank at least 2.
- Positive reduced depth strictly below nominal depth.
- Nominal budget of at least 50,000 nodes.
- Remaining reserve of at least 5,000 nodes and 10% of the nominal budget.
- Completed, valid, nondecisive reduced result not exceeding alpha.

At node 7,268, the calibration retained a nominal reserve of 92,732 nodes.

H4B5 subsequently identifies actionable certificates containing a continuation-history operation that changes its value. GAP selects the first such opportunity with a rejection margin from 0 to 32 native internal units.

The recorded event has a margin of zero.

### **4.3 H4A2 fresh certificate**

The director records a fresh TT certificate involving two TT probes and one reversible temporary position move.

That identifies the H4A2 updated-evidence route, rather than the zero-descendant H4A1 cached-return route.

Relevant implementation: [`search.cpp:1727–1798`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L1727-L1798).

The procedure:

1. Retains the original child position and original reduced-search result.
2. Probes the existing child TT entry and checks depth, bound, normalized score and cached quiet move.
3. Temporarily makes the cached reply through `Position::do_move`, without the worker's node increment.
4. Probes the successor TT entry and evaluates the native-compatible cutoff condition.
5. Undoes the temporary move and verifies restoration of position state.
6. Reconstructs the live history plan and passes it to the validated transaction.

There are no additional recursive searches in this certification route.

There are, nevertheless, additional TT probes and temporary position operations. These belong to the existing H4A2 certification mechanism and must not be attributed to the proposed passive observer.

This distinction is mandatory for correctness accounting.

### **4.4 Transaction semantics**

The plan can contain four operations:

| Table ID | History              | Mask bit |
| -------- | -------------------- | -------- |
| 1        | Main history         | 1        |
| 2        | Low-ply history      | 2        |
| 3        | Continuation history | 4        |
| 4        | Pawn history         | 8        |

C100 uses mask 4 and strength 100.

The transaction does not simply assign the archived after-value to the cell.

It validates all operations, including masked-out entries, against live before-values and native arithmetic. It then executes selected operations through the actual native update operator.

The implementation resolves the continuation-history context and verifies that the resulting table address equals `ss->continuationHistory`.

```
auto& table = continuationHistory[i][cap][pc][sq];

if (&table != ss->continuationHistory)
    return 100000;

return entry(table[o.a][o.b]);
```

A failed preflight returns without writing. An impossible mismatch during application aborts execution.

This is a validated single-thread transaction, not a general rollback-capable atomic transaction across all four tables.

## **5. Direct consumption pathways**

### **5.1 How the modified coordinate becomes accessible**

[`search.cpp:817–839`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L817-L839), `Search::Worker::do_move`, assigns the native stack's continuation-history pointer:

```
ss->continuationHistory =
    &continuationHistory
        [ss->inCheck]
        [capture]
        [dirtyPiece.pc]
        [move.to_sq()];
```

At the later search position, the native search constructs references to the preceding six move contexts.

[`search.cpp:1302–1308`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L1302-L1308):

```
const PieceToHistory* contHist[] = {
    (ss - 1)->continuationHistory,
    (ss - 2)->continuationHistory,
    (ss - 3)->continuationHistory,
    (ss - 4)->continuationHistory,
    (ss - 5)->continuationHistory,
    (ss - 6)->continuationHistory
};
```

The modified entry becomes relevant when a consumer uses one of these pointers corresponding to the preceding white pawn-to-f3 context, together with the black-bishop-to-c8 candidate coordinates.

The original root move is not encoded in this shared history address.

### **5.2 Pathway P01 — Quiet move ordering**

**Direct reader:** `MovePicker::score<QUIETS>()`

Source: [`movepick.cpp:228–249`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/movepick.cpp?utm_source=chatgpt.com#L228-L249).

The native score is approximately represented by:

\\[ S_q=2H\_{\mathrm{main}}+2H\_{\mathrm{pawn}} +\sum\_{j\in\\{1,2,3,4,6\\}}H_j +B\_{\mathrm{check}}+B\_{\mathrm{threat}}+B\_{\mathrm{lowply}} \\]

The five continuation-history terms have unit coefficients.

Consequently, if the exact watched entry is read once at its recorded modified value, with all other inputs unchanged:

\\[ \Delta S_q=4009-3579=\boxed{430} \\]

The value can influence:

- Partial insertion sorting.
- Relative ordering among quiet candidates.
- Membership in good versus bad quiet stages.
- Legal candidate rank once candidates are emitted and filtered.

The relevant thresholds are defined in [`movepick.cpp:278–354`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/movepick.cpp?utm_source=chatgpt.com#L278-L354).

The partial-sort threshold is:

\\[ T\_{\mathrm{sort}}=-3560d \\]

The good-quiet threshold is:

\\[ T\_{\mathrm{good}}=-14000 \\]

Hypothetical scores demonstrating a possible discontinuity. No such threshold crossing has been observed in the calibration case.

An important limitation is that MovePicker emits the TT move before normal quiet ordering. A modified score does not necessarily change the priority of a move already selected as the TT move.

Likewise, generated move scores may already have been cached in the MovePicker before a subsequent history update. A cell mutation does not retroactively rescore an existing move list.

**Case status:** Source verified; runtime consumption and ordering consequences unresolved.

### **5.3 Pathway P02 — Evasion ordering and quiescence search**

**Direct reader:** `MovePicker::score<EVASIONS>()`

Source: [`movepick.cpp:252–257`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/movepick.cpp?utm_source=chatgpt.com#L252-L257).

For noncapturing evasions:

\\[ S_e=H\_{\mathrm{main}}+H_1 \\]

The watched entry can contribute an immediate ordering-score difference of 430.

Capturing evasions use a different expression and do not directly consume this continuation entry through that score.

Quiescence search constructs a one-element continuation-history pointer array at [`search.cpp:2374–2382`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L2374-L2382).

This creates a possible pathway through noncapturing check evasions during quiescence search.

There is no corresponding direct dependency in ordinary capture scoring.

**Case status:** Source verified; no observed case-specific consequence.

### **5.4 Pathway P03 — Continuation-history pruning**

**Direct reader:** `Search::Worker::search()`, Step 15.

Source: [`search.cpp:1393–1426`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L1393-L1426).

For applicable non-root, noncapturing, nonchecking candidates:

\\[ H=H_1+H_2+H\_{\mathrm{pawn}} \\]

The first continuation-history pruning condition is:

\\[ H<-4136d \\]

With a single matching operand and unchanged other state:

\\[ \Delta H=430 \\]

A direct causal effect is possible if:

\\[ H\_{\mathrm{OFF}}<-4136d \\]

but

\\[ H\_{\mathrm{OFF}}+430\geq-4136d \\]

The same history aggregate then receives a main-history contribution:

\\[ H^\*=H+\operatorname{trunc} \left(\frac{69H\_{\mathrm{main}}}{32}\right) \\]

It adjusts the local pruning-depth estimate:

\\[ d\_{\mathrm{prune}}= d\_{\mathrm{initial}}+ \operatorname{trunc} \left(\frac{H^\*}{D\_{\mathrm{LMR}}[d]}\right) \\]

The divisor table at `search.cpp:92–93` contains values from 2761 to 3637.

The +430 perturbation is smaller than these divisors. Thus, with one matching read and otherwise identical inputs, it can change the integer pruning-depth estimate by at most one ply.

That changed estimate can influence:

\\[ V\_{\mathrm{futility}}= V\_{\mathrm{static}}+ 119d\_{\mathrm{prune}}+ 90I(V\_{\mathrm{static}}>\alpha)+164 \\]

and the subsequent SEE threshold:

\\[ T\_{\mathrm{SEE}}=-23\max(d\_{\mathrm{prune}},0)^2 \\]

The watched cell therefore has direct dependencies on:

| Decision                       | Dependency                                 |
| ------------------------------ | ------------------------------------------ |
| Continuation-history rejection | Direct                                     |
| Parent-node futility pruning   | Through integer pruning-depth adjustment   |
| SEE pruning                    | Through adjusted depth threshold           |
| Move-count pruning             | Indirect through ordering and rank         |
| Capture/check-specific pruning | No direct read of this cell in that branch |

The positive mutation can locally make a candidate less likely to be pruned, but this is not equivalent to improving the final root decision.

**Case status:** Verified mechanism; threshold crossings not established.

### **5.5 Pathway P04 — Late move reduction and re-search**

**Direct reader:** `Search::Worker::search()`, Step 18.

Source: [`search.cpp:1549–1584`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L1549-L1584).

For noncapturing candidates:

\\[ S= \operatorname{trunc} \left( \frac{ 2252H\_{\mathrm{main}} +1126H_1 +1093H_2 }{1024} \right) \\]

The reduction accumulator is adjusted by:

\\[ r\leftarrow r- \operatorname{trunc}\left(\frac{439S}{4096}\right) \\]

For an isolated +430 change in the first continuation-history term:

\\[ \frac{1126\times430}{1024}\approx472.83 \\]

The resulting history-statistic increase is approximately 473 units.

The corresponding reduction change before subsequent scaling is approximately:

\\[ \frac{439\times473}{4096}\approx50.7 \\]

This is only about 0.05 of a ply in the fixed-point reduction accumulator. But the actual searched depth is obtained through integer quantization:

\\[ d= \max\left( 1, \min\left( d\_{\mathrm{nominal}}- \operatorname{trunc}(r/1024), d\_{\mathrm{nominal}}+2 \right) \right)+I\_{\mathrm{PV}} \\]

A small accumulator difference can therefore produce an entire ply of changed effective depth if it crosses an integer boundary.

### **LMR quantization sensitivity**

Illustrative isolated 51-unit reduction change. Nominal depth 10, non-PV, no additional scaling.

Original reduction accumulator

**1050**

800

1024 boundary

1200

Original

# **9 ply**

r = 1050

Modified

# **10 ply**

r = 999

The integer boundary is crossed: effective depth changes by one ply.

The complete native accumulator contains additional adjustments, including PV status, TT state, move rank, cutoff status, correction history and ALL-node scaling. The illustration isolates the history contribution only.

Other verified depth dependencies include:

- **Step 19:** When LMR is skipped, the accumulator is compared against thresholds 5234 and 5487 (`search.cpp:1978–1987`).
- **Step 18 re-search:** A reduced search returning above alpha may receive a different depth or a deeper verification (`search.cpp:1671–1693`).
- **Step 20 PV verification:** A qualifying fail-high or first move can trigger full PV search (`search.cpp:1993–2016`).
- **Child hindsight adjustments:** Changed prior reduction may affect the child's depth calculation (`search.cpp:1043–1047`).

The first two are direct or immediate depth dependencies. Re-search and hindsight behavior can be secondary consequences.

**Case status:** Source verified; no evidence yet of an actual depth-boundary crossing.

### **5.6 Lag-specific consumption**

A subtle distinction concerns which preceding-move lag is actually relevant.

| Lag from preceding move | Quiet ordering | Pruning | LMR | History updates |
| ----------------------- | -------------- | ------- | --- | --------------- |
| 1 ply                   | Yes            | Yes     | Yes | Yes             |
| 2 plies                 | Yes            | Yes     | Yes | Yes             |
| 3 plies                 | Yes            | No      | No  | Yes             |
| 4 plies                 | Yes            | No      | No  | Yes             |
| 5 plies                 | No             | No      | No  | Yes             |
| 6 plies                 | Yes            | No      | No  | Yes             |

These are the structural dependencies in the native source.

For this specific white-pawn/black-bishop pair, ordinary alternating-color search restricts matching contexts to odd lags. Thus the first- and third-lag ordering paths, first-lag pruning/reduction paths, and first-, third- and fifth-lag update paths deserve particular attention.

The observer should nevertheless match actual native addresses rather than assume lag identity.

### **5.7 Root-level implications**

A direct root-level use of this particular cell is not expected under the ordinary initialized root stack.

The initial preceding-move contexts are sentinels, as defined in `search.cpp:416–427`, and do not represent a white pawn moving to f3.

The principal mechanism is therefore expected to occur in a descendant search, with subsequent propagation to root candidate scores, aspiration behavior or resource allocation.

This is an important constraint on the diagnostic design: root-only telemetry is insufficient for identifying the first relevant memory consumption.

## **6. Overwrite and subsequent update pathways**

### **6.1 Native update helper**

Source: [`search.cpp:2629–2658`](https://github.com/walterniemi/LOBE/blob/922bbe7f71765180e4d1271345c9311cb4dc7bcf/Stockfish2LOBE/engine/src/search.cpp?utm_source=chatgpt.com#L2629-L2658).

The function `update_continuation_histories()` can read and subsequently update the exact watched entry.

Its six lag weights are:

Native continuation update weights

Lag 1

520

Lag 2

390

Lag 3

145

Lag 4

251

Lag 5

66

Lag 6

209

Before each update, the helper tests whether the entry is positive. This increments a consistency counter used to select the update multiplier.

\\[ M=[94,103,110,106,119,126,121] \\]

The update request is:

\\[ b_i= \operatorname{trunc} \left(\frac{b\\,w_iM_k}{65536}\right) +73I(i<2) \\]

When the position is in check, the helper only processes the first two lags.

### **6.2 Important consequence of the recorded positive values**

Both 3579 and 4009 are positive.

Therefore, if the first downstream access is the helper's positivity test, the isolated mutation does not initially change that Boolean outcome.

It can still change the subsequent bounded history-update arithmetic.

This produces a scientifically important distinction:

| Event                               | Interpretation                                     |
| ----------------------------------- | -------------------------------------------------- |
| First read                          | Modified entry is accessed                         |
| First different scalar              | Computed numerical result differs                  |
| First changed memory transition     | Later update produces a different value            |
| First consequential search decision | Ordering, pruning, depth or search control changes |

These events need not occur at the same node.

### **6.3 Native overwrite inventory**

| Source location        | Update pathway                                            |
| ---------------------- | --------------------------------------------------------- |
| `search.cpp:1071`      | Quiet TT fail-high reward                                 |
| `search.cpp:1083`      | Previous quiet-move penalty                               |
| `search.cpp:1693`      | Post-LMR continuation reward, bonus 1334                  |
| `search.cpp:2200–2203` | Previous-move reinforcement after qualifying outcome      |
| `search.cpp:2593–2603` | Best quiet reward and searched quiet maluses              |
| `search.cpp:2614–2615` | Previous-ply refutation penalty                           |
| `search.cpp:2629–2658` | Common continuation-history update implementation         |
| `search.cpp:2680`      | Quiet-history helper's continuation update                |
| `search.cpp:867–872`   | Complete native continuation-history initialization/reset |
| `search.cpp:1856–1863` | Existing intentional direct transaction                   |

The normal reset value is −586.

A reset would remove the original value distinction completely. Ordinary native updates may instead attenuate, preserve, amplify through coupled conditions, or eventually eliminate differences between trajectories.

### **6.4 Does a subsequent update erase the intervention?**

Not necessarily.

Ignoring integer truncation, if both trajectories subsequently apply the same bonus to the same cell:

\\[ \Delta h\_{\mathrm{next}}\approx \Delta h\left(1-\frac{|b|}{30000}\right) \\]

This explains how history differences can persist across multiple updates while gradually contracting under identical subsequent bonuses.

If the trajectories apply different bonuses, the simple contraction relationship no longer describes the complete difference.

Accordingly, the proposed observer must distinguish:

- First update attempt.
- First actual numerical change.
- First direct search consumption.
- Whether the two aligned trajectories have reconverged at the watched cell.

A write event alone does not prove the initial perturbation was erased.

## **7. Transposition-table and downstream control-flow interactions**

The watched continuation-history cell does not itself store a transposition-table key, depth, bound or evaluation.

The transaction does not directly write the TT.

However, the native search creates several feedback pathways.

| Native mechanism             | Source lines           | Relationship                                      |
| ---------------------------- | ---------------------- | ------------------------------------------------- |
| Initial TT probe             | `search.cpp:990–997`   | Supplies cached move, score and state             |
| Native TT cutoff             | `search.cpp:1054–1107` | Can update watched history before returning       |
| TT-first move selection      | `movepick.cpp:285–290` | May override history-based ordering               |
| Singular extensions          | `search.cpp:1442–1498` | Depends on TT evidence and excluded-move search   |
| Static-evaluation TT write   | `search.cpp:1030–1031` | Indirect consequence of visited positions         |
| ProbCut TT write             | `search.cpp:1285–1286` | Indirect consequence of search path               |
| Main-search TT write         | `search.cpp:2229–2233` | Records resulting score, bound, depth and move    |
| Quiescence TT write          | `search.cpp:2488–2490` | Records subsequent quiescence result              |
| Root score/PV update         | `search.cpp:2045–2113` | Converts child search outcomes into root evidence |
| Beta cutoff and alpha update | `search.cpp:2122–2148` | Can alter remaining candidate investigation       |

### **Potential native feedback loop**

Verified structural dependencies. This is not a reconstructed runtime trajectory.

A further downstream mechanism is particularly relevant to fixed-node investigations.

At `search.cpp:2119–2120`, native tie handling uses bits of the current node counter when considering an equal-valued alternative.

Consequently, an earlier change in resource consumption could eventually affect a later decision even if its local scores are equal between the two arms.

The eventual divergence need not remain a simple function of the original history difference.

# **Task B — Existing telemetry capability audit**

## **8. What the existing S019 and H4B5 instrumentation can establish**

The existing infrastructure is substantial. Most of the required root-level observation has already been designed and validated in earlier S019 increments.

The principal limitation is its scope, rather than a lack of telemetry generally.

### **8.1 Existing telemetry layers**

| Component                       | Existing observations                                                         | Limitation                          |
| ------------------------------- | ----------------------------------------------------------------------------- | ----------------------------------- |
| `LobeDecision::Trace`           | Root visits, rank, depths, bounds, statScore, node costs, PV/re-search flags  | Root only; separate build mode      |
| `LobeReplay::Record`            | Scoped search calls, TT state, history mutation counts, return reason, digest | No continuous logical-cell tracking |
| `LobeHistoryAblation::Journal`  | Exact selected history mutations                                              | Restricted historical replay scope  |
| `LobeLiveHistory::Live`         | Certificate, position key, reconstructed plan                                 | Intervention-local                  |
| `LobeUpdatedEvidence::Evidence` | Primary/successor TT certificate                                              | Certification-local                 |
| `LobeH4Observatory::Observer`   | Eligible root trials and cumulative prior effort                              | Not a complete root lifecycle       |
| `Plan::dump()`                  | Selected mutation, before/after values, mask, counters                        | No downstream consumer tracking     |
| UCI trace                       | Reported depth, score, nodes, PV, final move                                  | Cannot resolve internal decisions   |

A key implementation constraint appears at `search.cpp:73–79`: `LOBE_SCR_OBSERVE` and `LOBE_SCR_R1` cannot simply be enabled together.

H4B5 uses the R1/replay/history/H4A/H4A2/H4B build chain, not the earlier independent S019 root observatory build.

Consequently, the existence of the S019 root visit schema does not imply that complete root visits were archived for H4B5.

### **8.2 Capability matrix**

**Exact intervention identity**

Certified plan and mutation records

Available

**First read of modified entry**

No downstream logical-coordinate read trace

Missing

**First consequential decision**

No aligned consumer and branch outcomes

Missing

**Overwrite before consumption**

Mutation journals are scope-limited

Missing

**Root candidate rank changes**

H4B eligible trial rank; S019 root schema

Partial

**Descendant ordering score changes**

No MovePicker score provenance

Missing

**Reduction calculation changes**

Requested depth and root statScore exist in relevant modes

Partial

**Pruning decisions**

Scoped return reasons; no exact candidate branch operands

Partial

**Root candidate node allocation**

Selected reduced visits, not complete disjoint H4B5 intervals

Partial

**Downstream context identity**

No continuous position/path identity for watched consumers

Missing

### **8.3 Archived visible divergence**

The director's record supplies the following checkpoints.

### **Recorded computational timeline**

| Last common reported D14  | 39,718 nodes |
| ------------------------- | ------------ |
| OFF D15 checkpoint        | 81,599 nodes |
| OFF actual final nodes    | 100,120      |
| C100 actual final worker nodes | 100,100      |

Identical reported root PVs through D14 do not establish identical internal search trajectories.

The original mutation occurred with more than 92% of the nominal node budget remaining. A substantial number of intervening search events are therefore unobserved.

### **8.4 Existing parsers to retain**

The following Python infrastructure should be reused rather than replaced:

| Existing parser/module | Reuse                                                                                  |
| ---------------------- | -------------------------------------------------------------------------------------- |
| `run_observatory.py`   | Position-history reconstruction, legal moves, UCI normalization, root trace validation |
| `h4b_protocol.py`      | Discovery parsing, selector encoding and action auditing                               |
| `h4b5_protocol.py`     | Frozen eligibility and selection reconstruction                                        |
| `audit_h4b5.py`        | Result identity and archive consistency checks                                         |
| `run_h4b5.py`          | Historical execution configuration and provenance model                                |
| `history_factorial.py` | Existing signature and history-analysis infrastructure                                 |

Only a targeted record parser, event-alignment logic and interval-accounting extension would be necessary.

### **8.5 Missing observation fields**

The genuinely missing information is:

1. Exact logical-coordinate consumption after intervention.
2. First subsequent write attempt and changed after-value.
3. Native consuming function and continuation lag.
4. Descendant search-context identity.
5. Actual ordering score and consequential ordering outcome.
6. Local reduction accumulator and quantized searched depth.
7. Pruning operands, thresholds and branch outcomes.
8. Complete nonoverlapping root-candidate node intervals.

Existing fields should be retained for admission, certificate, mutation, root iteration, aspiration attempt, depth, bounds, counters and provenance.

**Telemetry sufficiency verdict: insufficient for complete causal reconstruction.**

# **Task C — Minimal passive instrumentation proposal**

## **9. CFA targeted continuation-history watch**

Proposed diagnostic identifier: **CFA-CHW1**.

This is a descriptive identifier for a conditional experiment, not an implemented module or a new engine architecture.

### **9.1 Scope**

Watch exactly one physical history entry corresponding to:

```
table   = 3
context = 85
a       = 11
b       = 58
```

Equivalent native address:

```
continuationHistory[0][0][W_PAWN][SQ_F3][B_BISHOP][SQ_C8]
```

Resolve the actual table address once per search request.

Do not repeatedly scan the continuation-history block. Do not maintain a map of arbitrary history entries.

Use the native address locally for matching, but emit only logical coordinates in the archive.

### **9.2 Watch activation**

The scientific observation window begins immediately after the certified transaction boundary at node 7,268.

The preferred comparison uses:

- Event-matched OBS with mask zero.
- Event-matched C100 with mask four.

Both arms use the same existing certificate and selector. Both activate the watch at the equivalent completed transaction boundary.

This avoids introducing certification asymmetry into the primary comparison.

The original OFF archive remains the native-behavior reference.

### **9.3 Watch state**

### **Proposed diagnostic state machine**

**Inactive**

No watch until exact event matches

**Armed**

OBS = 3579 · C100 = 4009

**Read detected**

Identify consumer, lag and context

**Write detected**

Record update attempt and new value

**Targeted decision outcome**

Ordering, pruning, depth or coupled update

**Final reconciliation**

Counters, root allocation and passive parity

The observer must not automatically stop on the first numerical read. That read may have no consequential control-flow effect.

It must retain a bounded sequence of watched accesses until completion or explicit diagnostic overflow.

## **10. Proposed observation schema**

### **10.1 Common fields**

| Field                       | Purpose                                             |
| --------------------------- | --------------------------------------------------- |
| `schema_version`            | Stable parser interpretation                        |
| `case_id`, `arm`            | Calibration identity                                |
| `sequence`                  | Exact temporal ordering, including same-node events |
| `event_type`, `site_id`     | Read, write, score, decision or interval            |
| `node`                      | Actual worker node counter                          |
| `iteration`, `attempt`      | Iterative-deepening and aspiration identity         |
| `root_move`, `current_move` | Root attribution and candidate identity             |
| `position_key`              | Existing position identity                          |
| `ply`, `lag`                | Stack context                                       |
| `node_type`, `cut_node`     | Search context                                      |
| `depth`, `alpha`, `beta`    | Comparable decision state                           |
| `excluded_move`             | Distinguish singular verification contexts          |
| `path_identity`             | Distinguish repeated/transposed visits              |
| `history_value`             | Exact observed native operand                       |
| `mutation_epoch`            | Number of preceding changed watched-cell writes     |

The transaction's original value of 3579 and immediate C100 value of 4009 belong in the trace header.

After trajectory divergence, the original-arm value must be obtained from an actual aligned OBS record. It must not be assumed to remain 3579 indefinitely.

### **10.2 Consumer-specific fields**

| Consumer         | Additional necessary information                                              |
| ---------------- | ----------------------------------------------------------------------------- |
| Quiet ordering   | Aggregate score, ordering stage, emitted rank, whether TT-first               |
| Evasion ordering | Score, stage, emitted rank, main/qsearch distinction                          |
| History pruning  | Aggregate history, threshold, Boolean outcome                                 |
| Futility/SEE     | Adjusted pruning depth, threshold and actual branch outcome                   |
| LMR              | `statScore`, reduction accumulator, effective depth, applicable scaling flags |
| Step 19          | Accumulator and actual requested depth                                        |
| History update   | Before, requested bonus, after, lag, multiplier, positivity outcome           |
| Root interval    | Start node, end node, candidate, completion and bounds                        |

Only emit the consumer-specific payload when the watched coordinate participates.

### **10.3 Native observation points**

Every proposed source modification has a specific scientific justification.

| Proposed source hook                              | Unresolved question                                                   |
| ------------------------------------------------- | --------------------------------------------------------------------- |
| `movepick.cpp:228–257`                            | When does the cell first enter a move score?                          |
| `movepick.cpp:317–371`                            | Does the changed score alter actual stage or ordering?                |
| `search.cpp:1393–1426`                            | Does the cell alter a pruning decision?                               |
| `search.cpp:1553–1584`                            | Does the changed statistic alter quantized search depth?              |
| `search.cpp:1978–1987`                            | Does it alter Step 19 requested depth?                                |
| `search.cpp:2643–2655`                            | Is the perturbation updated before consequential consumption?         |
| `history.h:69–81` or equivalent exact write hooks | Was the watched entry assigned or updated through an unexpected path? |
| `search.cpp:1842–1886`                            | Where should both arms establish the matched observation boundary?    |
| `search.cpp:1501–1515, 2019–2029`                 | Which root candidate receives subsequent computational resources?     |

No search threshold, bonus, move-ordering formula or pruning policy is proposed for modification.

### **10.4 Preserve native operands**

A watch must capture the value already loaded by native computation.

The preferred implementation would bind an existing native read to a local scalar and pass that same scalar to the observer and the unchanged calculation.

Avoid a generic hook that blindly reads every history entry twice.

Likewise, the observer should reuse native outcomes from branch evaluation rather than perform additional SEE tests, legality checks, TT lookups or searches.

This preserves the distinction between observation and computation.

### **10.5 Ordering requires more than a score**

A single changed move score does not establish a changed move order.

For each MovePicker instance that actually consumes the target coordinate, the observer should preserve enough existing local information to reconstruct:

- The affected score.
- The applicable partial-sort boundary.
- Competing scored candidates where necessary.
- The actual emitted sequence and stage until the relevant decision is resolved.

This may require one bounded score-list snapshot for a touched MovePicker.

The snapshot must reuse already-generated moves and scores. No additional move generation, sorting or native-state modification is authorized.

Other MovePicker instances remain unlogged.

## **11. Root-candidate node allocation**

The pinned search already maintains native root effort:

```
rm.effort += nodes - nodeCount;
```

Source: `search.cpp:2045–2049`.

Earlier S019 observation also records a root visit's node start and cost at `search.cpp:1501–1515` and `2024–2029`.

The preferred instrumentation should reuse these existing boundaries.

The accounting identity is:

\\[ N\_{\mathrm{actual}} = \sum_m\sum_j \left(N^{\mathrm{end}}\_{m,j} -N^{\mathrm{start}}\_{m,j}\right) +N\_{\mathrm{unattributed}} \\]

Each interval is half-open:

\\[ [N\_{\mathrm{start}},N\_{\mathrm{end}}) \\]

A root interval includes all descendants and re-searches performed within that visit.

Descendant intervals must not be added again to the root total.

### **Nonoverlapping node accounting**

Illustrative intervals, not observed calibration measurements.

Stopped or incomplete visits must remain in the resource ledger even when their score cannot be accepted as valid search evidence.

The final ledger should distinguish:

\\[ \Delta N(m)=N\_{\mathrm{C100}}(m)-N\_{\mathrm{OBS}}(m) \\]

for `f2f3`, `a3a4`, `e1e6` and all other candidates.

The total displacement must reconcile to the difference in actual final node counts, including any unattributed work.

## **12. OFF and C100 alignment after trajectory divergence**

A matching node counter is not a sufficient event identity.

Two searches can reach the same position at different node counts, or reach different positions at identical node counts.

### **12.1 Alignment hierarchy**

| Level | Matching method                                                | Evidential meaning                       |
| ----- | -------------------------------------------------------------- | ---------------------------------------- |
| A     | Exact ordered event prefix and search context                  | Strongest pre-divergence comparison      |
| B     | Same root candidate, position key, move, ply and search window | Comparable local computation             |
| C     | Same position/move but different depth, bounds or path         | Related computation, not identical state |
| D     | Same root candidate and iteration                              | Aggregate resource comparison            |
| E     | No meaningful counterpart                                      | Divergent or unmatched event             |

A robust context identity should include the ancestor move sequence or a verified representation of it, position key, node type, effective depth, alpha/beta and excluded-move state.

Existing stack and position information should be reused. A targeted path snapshot can be constructed only when a watched event occurs, avoiding full-tree logging.

Position keys alone do not fully encode repetition history, rule-50 state or the entire computational state.

### **12.2 First consequential divergence standard**

An event qualifies as a strong candidate for first consequential divergence when:

- The two arms have meaningfully equivalent pre-decision context.
- The watched operand differs.
- Other relevant recorded inputs agree.
- The native computed outcome differs.
- The difference changes actual search ordering, pruning, depth, or search-control behavior.

An offline recalculation using the alternative operand can strengthen the attribution without changing either engine's execution.

The observer may establish the earliest *observed* consequential use of the watched coordinate. It must not claim the earliest global search divergence if unobserved mechanisms remain possible.

### **12.3 Competing explanations**

The following outcomes must remain admissible:

| Observation                                              | Interpretation                                                                    |
| -------------------------------------------------------- | --------------------------------------------------------------------------------- |
| Cell is read, but ordering and branches agree            | Numerically different but not yet consequential                                   |
| Cell is updated before ordering consumption              | Perturbation may propagate through native learning                                |
| Cell changes effective depth                             | Supports F08→F02 pathway                                                          |
| Cell changes pruning outcome                             | Supports F08→F03 pathway                                                          |
| Cell changes emitted candidate order                     | Supports F08→F01 pathway                                                          |
| Root allocation changes without a resolved local trigger | F05 observed; upstream mechanism unresolved                                       |
| No post-transaction use of the cell is found             | Re-examine certificate side effects, coverage, provenance and hidden dependencies |

The last case must not be interpreted automatically as proof that the cell caused no effect.

## **13. Correctness and parity requirements**

The following gates are mandatory for any later implementation.

### **Proposed acceptance checklist**

Planning register only. None of these future implementation gates has been executed.

Exact disabled-mode historical benchmark parity

Identical perft results and splits

Identical normalized scored UCI traces, including bestmove/ponder

Identical actual final nodes for each corresponding arm

Zero observer-induced recursive searches

Zero observer-induced TT probes

Zero observer-induced history mutations

Zero observer-induced position modifications

No observer changes to stop-check cadence

Explicit trace-overflow failure

Reconciled read, write, decision and interval counters

Exact event selector and intentional C100 transaction reproduced

Complete compiler, build, executable, network and hardware provenance

### **13.1 Separate action accounting**

The C100 intervention and its existing certificate are not part of the passive observer.

| Operation                       | Existing certificate/action | New passive observer |
| ------------------------------- | --------------------------- | -------------------- |
| Additional recursive searches   | 0                           | 0                    |
| Fresh certificate TT probes     | Recorded 2                  | 0                    |
| Temporary certification move    | Recorded 1, undone          | 0                    |
| Intentional history mutations   | 1 in C100                   | 0                    |
| Immediate additional nodes      | 0                           | 0                    |
| Direct root-score modifications | 0                           | 0                    |

Passive parity means OBS-with-watch matches archived OBS/OFF behavior, and C100-with-watch matches archived C100 behavior.

It does **not** mean that C100 must match OFF. Their documented difference is the subject of the experiment.

### **13.2 Overflow behavior**

Use a fixed-capacity trace.

When capacity is exceeded:

- Set a permanent overflow indicator.
- Record dropped-event counts.
- Continue normal native search behavior where safely possible.
- Reject the complete diagnostic trace during offline acceptance.

No silently truncated trace qualifies as complete evidence.

# **Task D — Computational cost proposal**

## **14. Computational economics**

All cost figures in this section are engineering estimates, not measurements.

The diagnostic observer must be optimized for minimal perturbation, but it is not a production engine feature.

### **14.1 Hot-path strategy**

Use hierarchical filtering.

First compare candidate piece and square against `B_BISHOP` and `SQ_C8`. Only then test whether a participating continuation-history pointer equals the watched context.

If the coordinate does not match, the observer performs no record construction.

| Operation                      | Estimated additional work                       |
| ------------------------------ | ----------------------------------------------- |
| Disabled compile configuration | No diagnostic operations in compiled hot path   |
| Runtime-inactive watch         | Flag check where applicable                     |
| Active nonmatching candidate   | Piece/square comparisons and predictable branch |
| Matching candidate             | One or more native pointer comparisons          |
| Confirmed watched read         | Scalar capture and bounded counter updates      |
| Confirmed watched write        | Record native before/after values and bonus     |
| Decision outcome               | Small fixed-size record insertion               |
| Root visit interval            | Start/end counter capture and append            |
| Finalization                   | Deferred serialization after search             |

The nonmatching path should avoid string formatting, heap allocation, position serialization and pointer scans.

### **14.2 Proposed memory budget**

The following capacities are initial design choices requiring approval, not inferred requirements from measured case frequency.

### **Illustrative fixed-capacity telemetry buffer**

Watched access / decision records

256 KiB

2,048 × 128 B

Root visit intervals

192 KiB

4,096 × 48 B

Touched MovePicker snapshots

64 KiB

4,096 × 16 B

Counters and control state

4 KiB

Fixed allowance

Maximum proposed raw storage per diagnostic worker

# **516 KiB**

Approximately 0.50 MiB, excluding serialization and implementation-specific alignment.

Actual record sizes must be verified through `sizeof` checks if implementation is authorized.

This does not require the full earlier 16,384-visit S019 buffer or unrestricted descendant telemetry.

### **14.3 Expected observation frequency**

The modified coordinate is narrow. It requires the matching previous context and current bishop-to-c8 coordinate.

Therefore, exact matches should be significantly less frequent than general continuation-history accesses, but the actual frequency is unknown.

H4B5's recorded 13,583 root observations and 593 actionable opportunities cannot be used to estimate the frequency of descendant consumption of this particular history entry.

These are different denominators.

The proposed 2,048-record bound is a diagnostic allowance, not a prediction of 2,048 relevant accesses.

### **14.4 Illustrative cycle-cost model**

Let:

\\[ C\_{\mathrm{obs}}= n_f c_f+n_m c_m+n_r c_r+n_i c_i \\]

Where \\(n_f\\) counts filtering operations, \\(n_m\\) exact-context tests, \\(n_r\\) recorded events and \\(n_i\\) root intervals.

The calculator below explores hypothetical filtering overhead at the 200 ms target.

### **Unmeasured ARM64 filtering-cost sensitivity**

Filter checks per 100K search

**2,000,000**

Incremental cycles per check

**4**

Assumed CPU frequency

**2.5 GHz**

Illustrative filtering cost

# **3.20 ms**

Share of 200 ms budget

# **1.60%**

Simple cycle arithmetic only. Excludes cache misses, branch mispredictions, instruction overlap, record construction and serialization.

### **14.5 Logging volume**

Under the proposed fixed capacities:

- Raw in-memory records: approximately 516 KiB maximum.
- Serialized diagnostic output: provisionally around 1–3 MiB per arm at high occupancy.
- Dynamic allocations in the recursive observation path: target zero.
- Per-event disk I/O during search: target zero.

Serialization occurs after the native search has finished.

### **14.6 Timing and cache concerns**

Even passive observation can affect runtime through instruction-cache expansion, additional branches, register pressure, record-buffer writes and changed compiler inlining.

An unnecessarily broad hook in `StatsEntry::operator T()` would be particularly undesirable because it could affect every history read rather than only relevant continuation-history accesses.

Explicit consumer-local observation is preferable.

The compile-disabled build should remove observer code entirely. The runtime-disabled diagnostic build must also reproduce the archived native behavior.

The eventual production objectives remain:

| Production metric                      | Governing target |
| -------------------------------------- | ---------------- |
| Fixed-node decision budget             | 100,000          |
| Mobile decision deadline               | 200 ms           |
| Median matched-node overhead           | ≤3%              |
| P95 matched-node overhead              | ≤10%             |
| Dynamic predictor hot-path allocations | 0                |
| External inference dependencies        | 0                |

Those are future production targets, not measured performance of CFA-CHW1.

**A useful diagnostic observer can still be unsuitable for production.**

# **Task E — Conditional replay plan**

## **15. Minimal replay matrix**

The canonical CFA-I ceiling permits a maximum of four proposed 100K searches. It does not authorize them.

The preferred scientific design requires only two new calibration searches if the recovered archived controls and new-build provenance/parity gates permit reuse. Revision II independently verifies the historical case-specific baseline/action records.

### **15.1 Archived controls**

| Archived arm       | Purpose                                  | New expenditure |
| ------------------ | ---------------------------------------- | --------------- |
| OFF                | Native final decision and trace          | 0               |
| DISCOVERY          | Whole-root opportunity discovery         | 0               |
| Event-matched OBS  | Certificate and mask-zero parity         | 0               |
| Event-matched C100 | Historical active intervention reference | 0               |

These controls must be recovered and verified before relying on them for implementation acceptance.

### **15.2 Proposed new searches**

## **Phase 1 — Essential pair**

Conditional on separate authorization and provenance gates

# **200K**

**Search 1 — OBS-WATCH**

Mask 0, strength 100. Exact event-matched certificate and passive watch.

Establish native-equivalent consumption, updates and allocation.

**100K**

**Search 2 — C100-WATCH**

Mask 4, strength 100. Exact intentional mutation and identical passive watch.

Identify the earliest supported downstream consequential difference.

**100K**

### **Phase 2 — Conditional parity controls**

Only if separately justified and authorized

## **200K**

**Search 3 — OFF, watch disabled**

Verify the new executable's native baseline behavior against the historical OFF archive.

**100K**

**Search 4 — C100, watch disabled**

Isolate observer effects from intentional C100 behavior using the new diagnostic executable.

**100K**

If archived controls are incomplete or the rebuilt executable requires same-build controls before acceptance, the conditional parity arms should precede the watched pair.

The matrix defines the arms, not an inflexible execution order.

### **15.3 Exact experimental conditions**

The existing H4B5 runner configuration must be preserved.

| Configuration          | Requirement                                |
| ---------------------- | ------------------------------------------ |
| Native base commit     | `922bbe7f71765180e4d1271345c9311cb4dc7bcf` |
| Calibration case       | `h4b-060-18` only                          |
| Position               | Archived full move history                 |
| Nominal nodes          | 100,000 per search                         |
| Threads                | 1                                          |
| Hash                   | 32 MiB                                     |
| MultiPV                | 1                                          |
| Skill Level            | 20                                         |
| UCI limit strength     | False                                      |
| UCI Chess960           | False                                      |
| Syzygy probe limit     | 0                                          |
| Process initialization | Fresh process, `ucinewgame`, `isready`     |
| NNUE                   | Exact recorded network hash                |
| Native stop policy     | Unchanged                                  |
| Selector               | Exact frozen action-8 event identity       |
| OBS configuration      | `0 100`                                    |
| C100 configuration     | `4 100`                                    |

The historic native flags are:

```
-DLOBE_SCR_R1=4
-DLOBE_SCR_REPLAY
-DLOBE_SCR_H
-DLOBE_SCR_H1
-DLOBE_SCR_H4A
-DLOBE_SCR_H4A2
-DLOBE_SCR_H4B
```

Any new compile guard must be isolated from these mechanisms.

The event selector is now recoverable exactly through `h4b_protocol.selector()` from the authenticated trial e0001, including `support=0`. The exact selector is recorded in §20.

That field must not be guessed.

The original root position for identification is:

```
4r1k1/1b5p/p3p1p1/1p6/8/PB6/1bP2PPP/4R1K1 w - - 0 31
```

An isolated-FEN replay is not equivalent to the required full-history reproduction.

### **15.4 Nominal and actual node accounting**

| Accounting category                       | Nominal nodes |
| ----------------------------------------- | ------------- |
| Archived baseline reuse                   | 0 new         |
| Essential observed pair                   | 200,000       |
| Conditional parity controls               | 200,000       |
| Maximum proposed CFA-I replay expenditure | 400,000       |
| Executed in this investigation            | **0**         |

The nominal limits do not guarantee exact actual-node equality between different active arms.

Using the independently recovered historical actual worker counts as conditional reproduction targets:

\\[ 100120+100100=200220 \\]

The two essential searches would therefore consume approximately 200,220 actual nodes if they reproduce those recorded totals exactly.

Four equivalent reproductions would total approximately 400,440 actual nodes.

These are projections from independently verified archived worker counts, not newly measured expenditure. The original C100 stderr reports 100,100 actual nodes; OFF and event-matched OBS report 100,120.

Correctness benches, perft and any further referee work require separate approval and accounting. They are not free additions to the four-search research ceiling.

### **15.5 Stop conditions**

| Result                                                            | Required disposition                             |
| ----------------------------------------------------------------- | ------------------------------------------------ |
| Raw archive resolves the causal chain                             | Cancel replay proposal                           |
| Original source, network or full history cannot be verified       | Do not execute                                   |
| Disabled benchmark or perft mismatch                              | Halt                                             |
| Observation-only UCI or node mismatch                             | Reject instrumentation                           |
| Exact event selector fails to match                               | Halt                                             |
| C100 mutation differs from 3579→4009                              | Reject reproduction                              |
| Observer adds search, TT probes, history writes or position moves | Reject implementation                            |
| Trace overflow or unreconciled counters                           | Reject diagnostic evidence                       |
| Consequential pathway established within essential pair           | Stop; do not consume remaining ceiling           |
| Four searches exhausted without explanation                       | Record unresolved result; no automatic expansion |

## **16. Expected scientific outcomes**

The proposed observer is designed to distinguish four principal hypotheses.

### **Competing causal hypotheses**

H1

**Ordering-mediated interference**

A changed history score alters the emitted sequence, candidate rank or stage.

F08 → F01 → F05

H2

**Reduction-mediated interference**

A history contribution crosses a quantized depth threshold.

F08 → F02 → F05

H3

**Pruning-mediated interference**

A continuation-history, futility or SEE condition changes its outcome.

F08 → F03 → F05

H4

**Memory-update propagation**

The watched cell is updated first, transmitting the perturbation into later history state.

F08 → downstream unresolved

No hypothesis is presently ranked by estimated probability.

The source proves all four are computationally plausible. It does not provide frequencies or evidence sufficient to assign a scientifically defensible posterior probability to any of them.

## **17. Scientific disposition and limitations**

| Investigation requirement                        | Disposition    |
| ------------------------------------------------ | -------------- |
| Exact native source verified                     | **PASS**       |
| Coordinate encoding verified                     | **PASS**       |
| Native requested bonus verified                  | **PASS**       |
| Native transaction arithmetic verified           | **PASS**       |
| Direct reader pathways established               | **PASS**       |
| Relevant native update pathways established      | **PASS**       |
| Existing telemetry capability mapped             | **PASS**       |
| First actual downstream consumption identified   | Unresolved     |
| First consequential search divergence identified | Unresolved     |
| Candidate-specific node displacement quantified  | Unresolved     |
| Complete chess explanation of −54 cp regression  | Unresolved     |
| Independent case-local raw runtime archive verification | **PASS (Revision II)** |
| Diagnostic implementation                        | Not authorized |
| Native replay execution                          | Not authorized |

The original H4B5 raw archive is now available and independently inspected for the calibration. The remaining principal limitation is a genuine observation gap: existing logs do not identify post-transaction logical-cell consumers, overwrites, consequential branches or complete root-visit allocation.

The proposed observer identifier, buffer sizes, context schema, essential two-arm comparison and conditional reserve controls are engineering design decisions introduced in this report. They are not existing implementation features or empirically optimized parameters.

No native source, repository branch, search policy, predictor, validation population or holdout population has been modified or opened for experimentation.

## **18. Explicit implementation authorization request**

I submit the following conditional request to the Research Director for review and subsequent PI approval.

PROPOSED AUTHORIZATION · CFA-I-002-A

## **Case-local passive continuation-history observer**

| Scientific question                            | How does the certified +430 history mutation first alter native search behavior? |
| ---------------------------------------------- | -------------------------------------------------------------------------------- |
| Authorized coordinate sought                   | 3 / 85 / 11 / 58                                                                 |
| Source base                                    | `922bbe7`                                                                        |
| Policy modifications                           | None                                                                             |
| Additional recursive searches from observation | Zero                                                                             |
| Preferred replay expenditure                   | 2 × 100K nominal                                                                 |
| Absolute CFA-I ceiling                         | 4 × 100K nominal                                                                 |
| Population                                     | One historical calibration case                                                  |
| Current authorization                          | Pending                                                                          |

I recommend separating authorization into three gates:

**Gate A — Archive recovery.** Case-specific results and referee witnesses recovered and independently verified in Revision II; native binary/network bytes and new-build provenance remain prerequisites for any replay. Internal consumption telemetry remains insufficient.

**Gate B — Implementation and correctness.** If the causal gap remains, approve the isolated passive observer and its separately accounted correctness tests.

**Gate C — Calibration replay.** Only after reviewing correctness and provenance, authorize the essential pair or, where justified, the complete four-arm ceiling.

No gate is granted by submission of this report.

## **19. Final engineering conclusion**

The most significant source-level discovery is the precise semantic identity of the modified memory:

\\[ \boxed{ H[ \text{noncheck}, \text{noncapture}, \text{white pawn}, f3, \text{black bishop}, c8 ] } \\]

The intervention increased a shared predictive memory entry by 430 native units.

That change can influence quiet ordering, pruning, integer-quantized depth allocation and subsequent native history updates. These mechanisms can propagate through transposition-table feedback and search-resource competition, ultimately affecting root decisions unrelated to the original intervention candidate.

But the missing causal link remains missing.

We have established how the regression **could** have occurred. We have not yet established how it **did** occur.

The correct next engineering action is not to redesign Stockfish's history mechanisms, weaken continuation reinforcement or develop another predictor.

It is to observe one memory coordinate, recover its first consequential computational use, and determine whether that use explains the displacement of search resources.

**CFA-I-002 disposition: Static dependency investigation complete within the available source and documentary evidence. Internal causal reconstruction remains open. Implementation and replay withheld pending authorization.**


---

# 20. Revision II — Primary evidence recovery and engineering refinement

**Date:** 2026-12-03. **Scope:** Read-only source and archive analysis of h4b-060-18; documentation update on main only. The original CFA-I-002 source analysis remains in force except where expressly clarified below.

## 20.1 Evidence and independent verification

Reference snapshot: [main at 765902d4ac4ced08fd6aaa646aa03c13dbbb62ac](https://github.com/walterniemi/LOBE/tree/765902d4ac4ced08fd6aaa646aa03c13dbbb62ac). Additional context: [CFA-I-001 Archaeologist revision](https://github.com/walterniemi/LOBE/blob/765902d4ac4ced08fd6aaa646aa03c13dbbb62ac/ComputationalArchaelogistReport.md) and [CFA-I-003 Auditor report](https://github.com/walterniemi/LOBE/blob/765902d4ac4ced08fd6aaa646aa03c13dbbb62ac/IndependentScientificAuditorReport.md).

I independently recovered the repository ZIP bytes, computed SHA-256, read their central directories, decompressed the relevant case members, compared original stderr and normalized UCI records, and checked raw successor-log hashes and D26/D28/D30 values. This is offline archive processing, not engine execution.

| Witness | SHA-256 / finding |
|---|---|
| [Results ZIP](https://github.com/walterniemi/LOBE/blob/765902d4ac4ced08fd6aaa646aa03c13dbbb62ac/research/engine/evidence/CFA/S019-SCR-h4b5-results.zip) | a1fb451a2699a98fd045cee7a85eb8c57315beafd7f8b46434d221636d9ba9d5; 3,481,630 bytes; 522 members |
| Archived corpus-manifest.json | e961b15a9f5eaec557b8609a37999df6fa28349f68df4a56e8e2d11be4d33575; 7,739 bytes |
| [Referee ZIP](https://github.com/walterniemi/LOBE/blob/765902d4ac4ced08fd6aaa646aa03c13dbbb62ac/research/engine/evidence/CFA/S019-h4b5-referee-20261203-100210-referee-results.zip) | a1982466650254bc349a12b62fc325b389a1c52200938cd1adb1082c81b3b506; 90,885 bytes |
| Referee blind-referee-queue.json | 9ae36f105de8a448376516349aa7bc99786cbb40c74db1b7c6418cc3692b6676; matches protocol |
| Referee protocol results_sha256 | Matches original results ZIP digest |
| Referee manifest | 19/19 tasks complete; 296,551,149 historical nodes |
| Search executable / NNUE | Recorded hashes agree with Director; bytes not independently available |

The Archaeologist reports that the standalone corpus manifest differs from the archived byte witness only in CRLF/LF normalization. Use the archived manifest as authoritative; do not substitute normalized file bytes for the frozen hash. The evaluator [H4B5-report.json](https://github.com/walterniemi/LOBE/blob/765902d4ac4ced08fd6aaa646aa03c13dbbb62ac/research/engine/evidence/CFA/H4B5-report.json) retains the negative GAP decision. This supplement is a case-local engineering verification, not a new population-wide scientific audit.

## 20.2 Exact native execution witness

Raw members: h4b-060-18-e0001-OBS.stderr.txt and h4b-060-18-e0001-C100.stderr.txt. The original scoped provenance lines and H4A2 certificate lines agree exactly. Original return reason 13 is Full, not a cached immediate TT return. The native reduced child used 17 nodes, 13 main calls, 9 qsearch calls, 19 TT probes, 18 TT writes (18 changed), 21 history updates (21 changed), zero correction updates, stop counter 9 -> 96, and digest **8434822133768547146**. The original TT data were depth 5/value 1844, whereas the fresh certificate read depth 10/value 1649; these are different stages and must not be conflated.

The fresh certificate has path=2, stage=3, reject=0, requested=10, reduction=1, returned=1649, tt_bound=2, tt_move=3194, successor_hit=1, successor_value=-1649, successor_valid=1, restored=1, moves=1, probes=2. Its exact child position key is **15969731413078834860**, successor key **8894655960337395817**. Preserve all 64-bit keys/digests as decimal strings or unsigned 64-bit integers; JavaScript Number/IEEE-754 JSON decoding can round these witnesses.

The certified move is b7c8 (3194 = 49*64+58). The four-entry plan is:

| Seq | Table | Context | a | b | Before | Bonus | After | Applied in C100 |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 1 | 1 | 3194 | 0 | 213 | 695 | 888 | No |
| 1 | 2 | 1 | 3194 | 0 | 3123 | 483 | 3397 | No |
| 2 | 3 | 85 | 11 | 58 | 3579 | 488 | 4009 | Yes |
| 3 | 4 | 3376 | 11 | 58 | 7908 | 749 | 7934 | No |

Both transactions validated the same four-entry plan; OBS applied/changed zero and C100 applied/changed one. Both preserve nodes 7268, stop counter 96, root score -1649. The intentional write is the only selected history mutation; existing certification probes/temporary move are shared by OBS and C100. The original child already made native history and TT mutations. The new observer must not count those as observation overhead or mistake plan/preflight reads for downstream native consumers.

The exact frozen event selector, recovered from h4b-060-18-trials.json event ordinal 1, is:

```text
8 f2f3 16 12 8 10 11 -1649 -1649 0 7251 7268
```

The zero before the node interval is prior qualified leadership support. The full original move history is available from the case UCI records and independently in the referee raw position commands (60 plies plus the successor move). Reuse the original runner's full-history reconstruction and verify agreement, not the isolated FEN.

## 20.3 Actual nodes and visible divergence

I independently normalized scored UCI lines (remove time and NPS only; preserve score, depth, nodes, hashfull, PV and final bestmove/ponder). OFF/DISCOVERY/event-matched OBS agree exactly. OFF and C100 share 14 scored reports through D14, 39,718 nodes, -563 cp. The raw actual worker counts are:

| Arm | Final move | Actual worker nodes | Nominal overshoot |
|---|---|---:|---:|
| OFF | a3a4 | 100120 | 120 |
| OBS | a3a4 | 100120 | 120 |
| e0001 C100 | e1e6 | 100100 | 100 |

OFF D15 is at 81,599; C100 D15 is at 100,100. The D14-to-D15 report intervals are 41,881 and 60,382 nodes respectively: a difference of **18,501** (+44.18% relative to OFF). This is a reporting-interval displacement, not proof of 18,501 extra nodes assigned to any candidate or of equivalent completed D15 searches. The overall actual-node difference is -20; both remain subject to the native stop cadence.

The 20 DISCOVERY trials contain six actionable C100 opportunities. f2f3 is rank 8 in D12 (17 original child nodes), rank 22 in D13 (3 nodes), as reconstructed by CFA-I-001. No equivalent whole-root C100 trial stream exists, and H4B discovery does not cover all root visits. Complete candidate-specific allocation remains unresolved.

## 20.4 Same-family evidence, not extra independent families

The result manifest and raw e0010/e0014 action journals provide existing contrasts:

| Frozen selector | Event | Candidate | Continuation coordinate (table/context/a/b) | Before -> after | Final move | Actual nodes |
|---|---|---|---|---|---|---:|
| GAP | e0001 | f2f3 | 3/85/11/58 | 3579 -> 4009 | e1e6 | 100100 |
| MemoryGap | e0010 | e1e2 | 3/268/11/58 | 9738 -> 10068 | a3a4 | 100120 |
| RANDOM | e0014 | g2g3 | 3/86/11/45 | 5544 -> 5942 | g2g3 | 100086 |

The e0010 cached reply is also b7c8, but its preceding piece/destination context is different (white rook to e2, context 268). This strengthens the need to track the exact logical cell, not the bishop reply alone. The e0014 coordinate is white pawn to g3 / black bishop to f6; this is not the same intervention. These are different events in one family, not independent replicates or a dose-response experiment. No new arms for e0010/e0014 are proposed.

## 20.5 Referee evidence and chess-context distinction

Independently checked the raw UCI SHA-256 against each corresponding grade record, verified the successor move from its raw position command, and read exact non-mate/unbounded D26/28/30 reports. All values below are original mover (White) perspective, obtained by negating raw Black-side UCI values.

| Successor | Blinded task ID prefix | D26 | D28 | D30 |
|---|---|---:|---:|---:|
| a3a4 | b0a641f46e2e36c2 | -650 | -662 | -678 |
| e1e6 | 16f88b5a3b88b241 | -719 | -720 | -732 |
| g2g3 | 2392dc0be6c7bace | -728 | -723 | -742 |
| GAP minus OFF | | -69 | -58 | -54 |

The 15 cp range qualifies as a material regression (not major). RANDOM minus OFF is -78/-61/-64, range 17: unresolved under the frozen drift rule, not a qualified regression; GAP minus RANDOM is +9/+3/+10, range 7, no material difference. These comparisons have different reference pairs and must not be conflated. No new referee work needed for the recovered choices.

At all three qualifying checkpoints, Black's preferred reply to a3a4 is b7c8, the same move as the e0001 certificate. In the a4 child the corresponding first-lag continuation context is **88** (white pawn to a4), not 85 (white pawn to f3). Directly reinforcing the a4/Bc8 entry is therefore NOT what C100 did. The same move can recur deeper with context 85, but no evidence establishes that this happened. Watch address equality, not move-string equality. The D30 native PV retains rook activity and an advanced c-pawn; the intervention PV liquidates rooks and loses the a3 pawn (Bxa3 appears at all three checkpoints). This supports a chess-level explanation without identifying the computational trigger.

Raw successor log hashes: a3a4 ce6940408795612b10d07618e9257de0f25c155d8019329b99e7aeda7534f556; e1e6 42fd08def5d1aabddad8bafcec7def5db9616a0fec6e03488042aff1ece3a4cc; g2g3 9c4f2d8c23779b0c44eef574deb888221f285e9b2acd9b72c76eb185e0dc8e0a.

## 20.6 Minimal observation refinements (proposal only)

- Activate a read-only watch after the successful matched transaction in both OBS and C100. Track only 3/85/11/58. Record root intervals for the entire root request (including before activation and aborted visits); this is bounded root-only accounting, not unrestricted descendant logging.
- Record first actual native operand read, first update attempt and first changed write separately. A positive-sign read in update_continuation_histories has identical initial Boolean outcome (both values positive), but a subsequent update may preserve or attenuate the perturbation. Record subsequent exact watched writes and relevant coupled multiplier outcomes until the causal gap is resolved or trace ends.
- Prefer specific consumer-local hooks and existing update helper; avoid global StatsEntry read/write instrumentation unless static review demonstrates an otherwise uncovered write path. Initialization/reset is a separate lifecycle marker, not a normal post-arm write. No repeated table scans, new atomic loads when an existing scalar can be reused, extra SEE, TT probes, move generation, position modifications or recursive searches.
- Ordering: record already-computed scores and emitted move/stage/rank for touched MovePicker instances, including TT-first bypass and cached scores. Record no arbitrary sibling subtree. A touched picker may have no counterpart if a prior native cutoff or TT-first behavior prevents scoring. Label unmatched context, do not force alignment. A bounded touched-picker snapshot is conditional on necessity.
- For pruning and depth, retain actual native branch outcomes and enough operands for offline counterfactual recomputation (including lag, other history contributions, divisor, pre/post quantization/scaling, window, node type). The watched cell may not change the branch despite changing a number. Use existing native TT fields, never re-probe.
- Retain position key, root candidate, current move, iteration, attempt, ply, rule50, node type, window, excluded move and ancestor path for watched contexts only. A position key does not imply identical graph history or computational state. Match semantic context after divergence; mark ambiguous or missing counterparts. A targeted observation may establish the earliest **observed** consequential use, not prove earliest global divergence.
- Counter reconciliation: count exact watched reads/writes by site, attempts vs changes, records emitted/dropped, root interval coverage and explicit unattributed nodes. Include scope/category to distinguish native activity, existing certification/action and new observation. Do not claim the existing aggregate mutation digest proves full state identity.
- Keep prior fixed-capacity estimates and zero hot-path allocation requirement as unmeasured proposals. Defer serialization; overflow permanently invalidates the trace without silently altering the native search. No new unrestricted logging or predictor.

## 20.7 Updated gate and replay recommendation

Archive recovery for this case is now satisfied. Actual native behavior, exact mutation, raw referee qualification and chess-level differences are authenticated. The remaining mechanism is **CFA-F09 (incomplete explanation), with candidate upstream CFA-F08**; F01/F02/F03/F05 remain hypotheses. Source feasibility is not case execution. Calibration supplies zero C4 improvement families.

The recommended essential pair remains OBS-WATCH (mask 0, strength 100) and C100-WATCH (mask 4, strength 100), with the exact recovered selector above. Nominal expenditure 200,000; conditional expected actual nodes 200,220 if parity holds. Preserve existing H4B5 full-history, options, compile flags and native stop behavior. Prefer archived OFF/DISCOVERY/OBS/C100 controls when provenance and parity permit. If a same-build parity control is required, use **event-matched OBS with watch disabled**, rather than an OFF control that omits the certificate; keep archived OFF and separate disabled native bench/perft reference. The second reserve arm is C100 with watch disabled. Maximum four 100K calibration searches (400,000 nominal; projected 400,440 actual); no automatic use of reserve. Any correctness benchmarks, compilation or new measurements require separate approval and accounting.

No search or implementation is authorized by this report. The next decision is whether to authorize only the case-local passive observer and its correctness gates. Any later execution requires an independent PI authorization. Stop if a supported consequential link is identified, parity fails, trace overflows, provenance cannot be reproduced or the ceiling is exhausted. Do not proceed to a predictor or policy modification.

**Revision II disposition:** Primary archive and referee case verification PASS; native source map PASS; first downstream consumption, first consequential internal decision and complete candidate allocation UNRESOLVED. Native executable/network byte verification still pending for future replay. No source/implementation branch changes, no engine searches, no sealed-population access. New engineering choices: exact-cell hook narrowing, full-root interval accounting, same-build OBS control preference and explicit 64-bit serialization. All are proposals, not measured implementation properties.
