# SANI draft research modules — first tranche

Status: DRAFT / UNVALIDATED. Parent is the existing SANI sidecar branch.
No automation, engine searches, benchmarks, training or tests are launched on import.
No modifications to N003/N004, the existing sidecar modules, production or main.
The owner will control testing, run scheduling and acceptance.

## Modules
- isa001.py: exact pairwise, dual and scalar-corrected reference; immutable model,
  multiset feature deltas, inverse deltas, bounds and integer-width estimates.
- geo001.py: absolute piece-square features, legal chess delta oracle and
  attack/defense geometry. Requires python-chess; pseudo attacks are not legal
  move lists. Full board recomputation is intentional for correctness.
- evidence.py: draft score interval and split/provenance contract; no silent
  mixing of mate/tablebase/CP targets. Existing archives remain immutable.
- pol001.py: explicit caller-driven low-rank pairwise ranking model (NumPy).
  No native integration or assertion of strength. Use development pairs only.

Python 3.10+; NumPy and python-chess for dependent modules. Import as
`drafts.isa001`, etc. with the SANI directory on PYTHONPATH.

Suggested caller checks (not executed): multiset duplicates, extreme signed
weights, zero active features, random reversible deltas, special legal moves,
full recomputation after each transition, invalid removal, integer overflow
bounds, FEN/history differences, bound negation, split leakage, rank-fit
behavior and export parity. Keep test corpus separate from fitting data.

This package is a reference/prototyping library, not a native LOBE patch.
No automated test runner or CI changes are included.
