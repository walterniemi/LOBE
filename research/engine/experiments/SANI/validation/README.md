# SANI five-suite correctness gate

Run only in a separate checkout of research/sani-drafts after fetching the
validation commit. From that worktree root in PowerShell:

    py -3 -u research/engine/experiments/SANI/validation/run.py

Uses Python 3.10+, NumPy and python-chess already installed for research.
No package installation, engine processes, training, downloads, benchmark
games or production changes. Each suite runs in a separate subprocess with
a 50-second timeout (250 seconds total suite allowance plus setup/reporting).
Failures do not skip subsequent suites. Upload the printed ZIP, even on
failure. It contains suite logs/results, summary and source SHA256 manifest.
A nonzero exit indicates a failed or timed-out suite.

Tests cover synthetic signed ISA multiset arithmetic and rollback, exact
rational gauge/error/rounding and overflow refusal, standard-chess special
moves and multi-ply geometry/POL parity, explicit stage-preserving ordering,
evidence intervals/split isolation, budget/audit/overshoot and signed VOC,
default-off NX and exact delegation/fallback with frozen synthetic models.

The geometry control uses python-chess attackers queries and explicit
target pairs; both paths share the chess library. This is not independent
legal move generation, exhaustive Chess960 coverage, native timing, or an
Elo test. Synthetic acquisition/VOC fixtures do not establish label accuracy.
The test harness is separate from all draft implementations. Park or simplify
a failed prototype before additional investment; inspect the logs first to
distinguish a test/dependency issue from an implementation failure.

After this screen, focus on POL-SHARED (qualified candidate ordering, complete
cost accounting, baseline/Magnitude/combined comparisons) and ACQ-001 (N003
evidence, fixed tiers versus simple escalation versus adaptive acquisition).
Existing N003 is development data, not confirmation. Do not train on unresolved
labels or treat repeated children/tiers as independent. Competitive ladder:
fixed 100K nodes, 10+0.1s, 60+0.6s, then actual mobile budgets, with fresh paired
openings and independently authorized runs. No such searches are launched here.
