# SANI draft research library

Status: DRAFT / UNVALIDATED. Independent branch off existing SANI sidecar.
No engine searches, benchmarks, training, tests or downloads on import.
No changes to active N003/N004, existing SANI modules, main or production.
Owner controls test automation, scheduling, experimental gates and integration.

## Inventory

| Module | Prototype |
| --- | --- |
| isa001.py | Integer pairwise/dual/scalar arithmetic, reversible multiset deltas, quantization and overflow bounds |
| geo001.py | Piece-square IDs, legal-move delta oracle, pseudo-attack geometry, board/ISA make-unmake |
| evidence.py | Root-aligned CP intervals, score bounds, versioned identity and split checks |
| pol001.py | Offline learned low-rank position/candidate ranker and parameter export |
| voc001.py | Matched-budget signed gain, coverage, lineage-cluster uncertainty, ridge predictor and abstention heuristic |
| trajectory.py | Completed-iteration features and comparable score entropy |
| comp001.py | Activation-weighted SVD, symmetric quantization, sparse accumulator distortion and byte budgets |
| hpc001.py | Explicit-call timing, signed arithmetic oracle and cache-line estimates |
| endgame.py | Local Syzygy raw WDL/DTZ evidence and nomination; no rule-50 policy claim |
| integration.py | Factorial contrasts and multivariate Pareto accounting |

Python 3.10+; NumPy and python-chess for dependent modules. Set PYTHONPATH
to the parent SANI directory and import as drafts.isa001, drafts.geo001, etc.
No mandatory CLI or new dependencies installed. User may wrap functions in their
own existing test harness. Importing a module does not execute an experiment.

## Proposed input and output contracts

ISA accepts a finite immutable table of integer embeddings and fixed signed
readout weights; feature IDs are zero-based multiset occurrences. Full piece-
square features use 768 rows, capacity at least 32. Chess legality and game
history are caller-provided. Geometry currently recomputes attacks from the
board and is a correctness oracle, not a native performance implementation.

POL pairs require qualified sibling preferences, root-balanced weights, and
ordering logits with a consistent scale. Supply development-only examples;
the draft does not read N003 archives or enforce its own holdout split. No
integer activation parity or native integration is implemented.

VOC accepts explicit Identity/Outcome records with same-perspective independent
utility labels. Adapt E050 reports only after checking frozen assets, grades,
budget semantics and root history; do not impute missing grades. Actual node
counts and time are separate. Bootstrap/fit/measurement functions execute
only if explicitly called. Keep unresolved and catastrophic boundary cases
visible. No thresholds have been calibrated.

COMP uses row frequency as a proxy, not a guarantee of decision preservation.
Compare to directly trained small networks and held-out accumulated feature
sets. Quantized factors are not a Stockfish NNUE file format.

Endgame nominees use raw five-class WDL and are not a rule-50/DTZ-optimal policy;
exact tablebase search semantics take precedence over any model.

## Owner-driven validation suggestions (not run)

1. Exact ISA pair/dual/scalar parity, multiplicities, invalid removal, signed
   extremes, overflow proof and reversible feature deltas.
2. Legal special moves, random game trajectories, king moves and rollback;
   check full recomputation and available history.
3. Evidence bound negation, interval preference, unresolved and split leakage.
4. POL gradient finite differences, rank fit, integer export, frozen holdout.
5. VOC signed benefits/harms, actual budget mismatches, grouped uncertainty,
   trajectory censoring and threshold freeze; use equal-time confirmation later.
6. COMP weighted reconstruction, correlated sparse accumulators, quantization
   and matched-resident-byte controls; HPC scalar parity and independent timing.
7. Endgame raw WDL sign/parity and missing-table coverage; rule-50 and repetition
   must be handled separately by the engine.
8. Integration contrasts, complete-block coverage and resource Pareto checks.

These are untested reference prototypes, not accepted experiments or native
patches. Preserve the existing experiment identifiers, data schemas and
immutable archives. No production integration or competitive claim.

## Additional draft modules

- isa_learning.py: signed factorized residual evaluator with analytic Huber
  gradients, development-only fitting, integer parameter export and error audit.
  No QAT, NNUE export or native inference implemented; labels must be exact
  accepted CP targets aligned to the same perspective as the baseline.
- cascade.py: offline threshold policy with explicit costs and utility labels.
  Risk features must be known before escalation; report unresolved cases.
- memory.py: byte-budgeted heuristic hint cache simulator with depth-age and
  expected-value priorities. No search-bound reuse or production TT integration.

Validate analytic gradients against finite differences, verify integer output
against explicit pairwise arithmetic, and compare all learning/cascade/cache
experiments with frozen equal-resource controls. The user owns all execution.
