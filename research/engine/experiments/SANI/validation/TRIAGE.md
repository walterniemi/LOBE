# SANI triage: 28 original draft files at d0abfd7

Advance means correctness/development screen, not playing-strength promotion.
Simplify means retain only minimal interface/control; Park means no new
implementation or native port until upstream evidence warrants it. No deletion.
Immediate bets: POL-SHARED + frozen Magnitude M384, and ACQ-001 + N003.

| File | Decision | Reason / next gate |
|---|---|---|
| README.md | Simplify | Replace expanding narrative with this shortlist and executable gates. |
| __init__.py | Advance | Package only; no runtime overhead. |
| acquisition.py | Advance | Budgeted teacher policy; compare with fixed and simple escalation offline. |
| cascade.py | Park | A second runtime escalation policy before VOC evidence. |
| comp001.py | Park | Extra factor decoding may cost more than saved bytes; need matched small-net control. |
| comp_dictionary.py | Park | Dictionary indirection, residual gathers and correction table bandwidth. |
| e050_adapter.py | Simplify | Preserve read-only signed evidence bridge; no second allocation framework. |
| endgame.py | Park | Tablebase/rule-50 complexity; existing exact engine handling remains authoritative. |
| evidence.py | Advance | Essential identity, bounds and split contracts. |
| fixedpoint.py | Advance | Checked integer arithmetic and export; no new inference channel. |
| geo001.py | Simplify | Piece IDs/deltas and correctness oracle only; full-board attack extraction not hot path. |
| hpc001.py | Simplify | Timing and arithmetic controls; Python dispatch is not native evidence. |
| integration.py | Park | Factorial integration after components win individually. |
| isa001.py | Advance | Exact compact base representation, prerequisite of POL-SHARED. |
| isa_geometry.py | Simplify | Correctness oracle only; 64-target, two-color state and full attack graph are costly. |
| isa_learning.py | Park | Additional residual learner duplicates neural work before evidence. |
| isa_quantization.py | Advance | Gauge, width, rounding gates before native prototype. |
| isa_shared.py | Simplify | One shared projection/readout first; multihead corrections add bytes and work. |
| losses.py | Simplify | Observational gradient checks; no extra loss arms before N004. |
| memory.py | Park | Independent heuristic hint cache adds state and lifetime risk. |
| nx_controller.py | Simplify | Default-off, stage safety and fallback only; no integrated learned search yet. |
| pol001.py | Simplify | Low-rank independent offline comparator only. |
| pol_shared.py | Advance | Primary learned-ordering candidate; start with low rank and quiet stage. |
| risk001.py | Park | Difficulty is not marginal benefit; avoid another runtime head. |
| spectral.py | Park | Walsh/Fourier controls only after ordinary factorized representation wins. |
| trajectory.py | Simplify | Reuse existing telemetry; do not collect unused hot-path features. |
| voc001.py | Simplify | Signed benefit accounting; defer learned controller until E050 yield. |
| voc_policy.py | Park | No native adaptive policy before matched-budget counterfactual evidence. |

Advance 7; Simplify 11; Park 10. (Counts refer to the original 28-file
inventory, not validation or adapter files added afterward.)

## Minimal POL bridge

1. Freeze exact engine/network/compiler and M384 E020-F patch hashes. M384
   uses quiet normal pawn moves only, 384 for its seventh-rank proxy and 384
   for pawn attack on opposing rook/queen; interaction zero. Do not substitute
   true passed-pawn detection or apply to captures. Use existing native flags.
2. Trace one move-picker stage at a time: root/game identity and legal candidate
   set, UCI, native stage including protected TT priority, unmodified Stockfish
   ordering score, E020 flags, feature vector (rank initially 8), actual cost.
   Candidate set may be a legal subset at a given stage: pass that explicitly
   as the stage's legal set; never suppress an eligible candidate.
3. adapters.ordering_rows builds native integer baselines; Controller.order
   adds a capped residual only when explicitly enabled and model hash matches.
   It never changes stages/bounds/legality. Scores and caps share integer
   ordering units, not teacher CP. Missing features -> whole-stage fallback.
4. Fit only qualified development sibling preferences with disjoint games/
   openings/boards. Freeze residual cap and rank before holdout. Report
   recovery/regression/ties and overhead including projection construction,
   feature extraction, candidate scoring and rollback. No native bridge yet:
   the actual move-picker trace and C++ implementation are required.
5. Four arms: A frozen SF19, B M384, C SF+POL, D M384+POL. Same net, build,
   one thread, 32 MiB, pinned openings, reversed colors. If A/B use different
   architecture from C/D, rebuild matched controls first. Start with 100K
   nodes, then 10+0.1s and 60+0.6s on idle hardware. No games auto-launched.
   Record per-move elapsed, NPS, nodes, score, paired uncertainty. Gate: legal/
   perft/zero-residual parity, useful offline ranking, no material timing
   regression, and independently supported equal-time chess gain.

## Minimal ACQ bridge

Read immutable N003 v2 ZIP with common.archive_groups; verify root/selection
hashes and engine/network identity. Existing calibration is development only.
One target per canonical child board/game lineage; exclude in-check/terminal
children for static training, deduplicate transpositions before splitting.
Pass Identity(root, lineage, development, corpus, full engine, net, config)
and only earlier already-revealed reports to acquisition_targets. Keep audit
grades sealed for evaluation. Cost each independent tier in full (not 200K-50K).
One-stage plan reserves caps; actual overshoot is accounted, not hidden.
Do not execute further actions when actual remaining budget is exhausted.
Store selected IDs, audit frame, seed, inclusion probability, planned/actual
nodes, status and unresolved targets. The adapter never accepts cheap labels
as qualified. provisional_target provides a simple two-consecutive-score
drift heuristic, not a calibrated acceptance policy.

Compare fixed 50K/200K/1M (one direct tier each), simple escalation
(50K -> 200K, stop if two exact scores agree within frozen 25cp; otherwise
1M), and adaptive ACQ (same information and total acquisition cap).
Replaying archived counterfactual tiers must reveal reports only after the
policy selects and pays for them. Existing audit results may be used to
measure error/coverage afterward, not to select actions. Compare distinct
provisional/qualified labels and audited error/coverage per actual total nodes;
separately report screen, candidate discovery and deep audit costs. Use
common-qualified comparisons, missing counts and lineage-cluster uncertainty.
Freeze the acceptance rule and run a new independent cohort before training.
The adapter is not a native launcher or calibrated policy. An explicit offline
replay is available for saved N003 v2 ZIPs (including partial snapshots):

    py -3 -u research/engine/experiments/SANI/validation/n003_acq_replay.py --archive PATH_TO_N003_ZIP --teacher-budget 25000000 --out acq-replay.json

All five policies use the same nominal forced-node allowance and per-round
lineage cap. Both escalation policies use cumulative 20/60/100% caps to
reserve later-tier resources (unspent nodes carry forward). Actual archived node overshoot is charged and stops further
unaffordable actions. Adaptive uses a fixed pre-action static/teacher-gap
priority proxy; no fitting, audits used only afterward for evaluation.
No audit sampling in this replay; the planner's random audit behavior is
covered by regression fixtures. Fixed single-tier estimates and escalation
acceptance differ intentionally: compare coverage and error, not raw yield
alone. No production label is accepted.

## Fast test execution

    py -3 -u research/engine/experiments/SANI/validation/test_sani_drafts_fast.py

Four subprocesses, each capped at 35s, maximum 140s of child execution plus
setup overhead. Requires NumPy, not python-chess. Deterministic existing
quantization/ACQ/VOC/NX tests reused, plus board-free explicit-layout geometry,
projection arithmetic, adapter and audit tests. Full legal make/unmake
integration still requires validation/run.py with python-chess. No stub chess
module and no assertion that fixed layouts validate legal move generation.
