# LOBE-20 NEXTGEN — design and attribution

Five independent successor arms, each built from pristine S020
(96b1f64ec4b4bf725e6e5443fe99d14bac003f81). Each patch contains its own
lineage mechanism and exactly one new conceptual restriction or ordering change.
The original QUINTET source lineage is pinned at 8b80016666c2f44415629123addb4a5b59aa81eb.
This does not establish identity with any locally revised tournament binary.

| Arm | Source lineage | Incremental hypothesis |
|---|---|---|
| CONSENSUS | DISSENT-G1 | Both continuation histories must be positive before existing one-ply relief is applied. |
| ECONOMY | DISSENT-G3P | Existing pure-reporting relief requires a native reduction of at least two plies. |
| SALVAGE | DISSENT-G3X | Retain G2 LMR; restrict early relief to native futility deficits 0..111 internal units, native pruning depth <12, graded crossing retained; native SEE is unchanged. |
| OPTIONALITY | DEFER-G2I | Release pending capture FIFO after at most two emitted good quiets, then resume the native quiet iterator. |
| SURPRISE | ANCHOR-G2P | Require a valid prior TT lower-bound bit and value >= current beta in addition to the existing completed fail-low qualification. |

## Control hierarchy

COMP: full successor. OFF (-DLOBE20_OFF): all lineage and new interventions
disabled, expected S020 parity. COUNT (-DLOBE20_COUNT): COMP plus counters.
PARENT (-DLOBE20_SUCCESSOR_OFF): remove only the new mechanism, leaving the
committed parent mechanism intact. REF: independently build exact parent patch
with the original parent helper, checked by Git blob identities. PARENT and REF
are optional additional builds; direct successor-vs-parent racing requires both
bench and multi-position trace parity. G3X's earlier LMR-only switch remains in
the SALVAGE source but is not part of the default build suite.

The restriction is not a new coefficient optimization. CONSENSUS's continuous
agreement and ECONOMY's relative deficit are explanatory ideas only. This version
does not fit a model or tune weights. CONSENSUS retains G1 hindsight, ECONOMY and
SURPRISE retain pure reporting. No neural-network changes or additional recursive
probe are introduced.

## Counter interpretation

successor_eligible / successor_selected / successor_changed are arm-specific,
not comparable rates across engines:

- CONSENSUS and ECONOMY: otherwise applicable parent LMR event / retained /
  suppressed. The inherited applied counter records actual relief.
- SURPRISE: qualifying completed parent TT-failure signal / retained / suppressed.
  A suppressed signal need not imply an actual later search difference.
- SALVAGE: parent graded pruning boundary crossed / near-futility bypass attempted /
  rejected by successor despite parent arithmetic predicting local admission.
  rescued_search counts admitted rescues. If unchanged SEE rejects a tentative
  bypass, restore native futility best-value bookkeeping before continuing.
  Parent counterfactual is conditional on the observed state, not a replay.
- OPTIONALITY: good quiet emitted while captures pending / early FIFO emission /
  good quiet emitted after early release. The last indicates realized local
  reordering, not a full counterfactual search tree. Existing quiet-skip semantics,
  capacity, first-move guard and native ordinal reconstruction remain inherited.

These metrics establish natural activation, not causal playing-strength benefits.
Use single-thread fixed-node COMP/COUNT equality and both OFF controls; actual
node/time overhead and paired games remain primary. Default 128 diagnostic roots
at 100K and 1M. If a sparse mechanism fails activation, investigate with an
explicit independent cohort; do not tune or silently remove gates.

## Competitive protocol

Do not interrupt QUINTET. No automatic tournament launch. Proposed 700 paired
openings per arm at 100K nodes is a discovery screen, not a powered low-Elo
confirmation. Choose and freeze a new opening block and supply every previous
cohort as exclusions. Use identical reversed-color pairs across arms.
Native comparison answers competitiveness versus S020. Direct lineage comparison
answers whether the successor improves its immediate committed parent. Never
pool across different opponents, generations or search budgets. Keep equal-time
replication separate. Runner uses actual threefold/fifty-move outcomes and 300
ply cap, no score-based adjudication.

## CONTINUUM

Offline first: replay PGN with move history, find actual third-repetition
events and prospective claim positions, list legal alternatives and record
available recent evaluation comments. Optional independently requested fixed-depth
referee probes search each legal candidate with identical requested depth and
fresh UCI game state. Bound flags and actual reported depth are retained.
A nonrepeating legal move is not necessarily safe; a referee score is not a
calibrated expected game score. No repetition penalty, root-selection override,
or native CONTINUUM engine exists at this stage. Expected score objective remains
P(win)+0.5 P(draw), not simply minimizing draw rate.

## Verification status

See source-verification.json for committed patch context checks, in-memory reverse
reconstruction and exact-blob GCC helper tests in four configurations. Full
native builds, parity gates, Python runtime integration, activation and games
are pending. The implementation is for independent engineering review before racing.
