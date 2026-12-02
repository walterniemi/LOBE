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


## Strength-oriented upgrade (P0–P3)

The runner now extracts the frozen d0abfd73d465ea06fcedbc312b24d3dbd0c1fd97
draft package from local Git into a temporary directory. Current checkout
draft changes are not tested by this run and are listed in the manifest.
No source changes, packages, downloads or engine runs are performed.
Run the same PowerShell command above after fetching the latest validation
commit. A missing frozen Git object produces a diagnostic ZIP instead of
silently testing different code.

Additional screens:
- P0: zero/signed extreme arithmetic, fixed-point affine export parity,
  gauge/error certificates, measured synthetic rank reversals, ties and
  inconclusive certificates (reversals outside certificates are reported,
  not assumed impossible).
- P1: five Chess960 castling cases (stationary king/rook, swap), standard
  tactical history, debug parity, attacker capacity, invalid/malformed
  deltas and deliberately corrupted state. Both geometry paths still use
  python-chess, not an independent legal-move generator.
- P2: joint synthetic risk/VOC gates, one-node overshoot, nonfinite inputs,
  stable ties, zero-residual ordering and exact-boundary fallback. Offline
  ordering equivalence is not native search equivalence.
- P3: development-only fitting rejection (no successful fit invoked),
  cross-call frozen model root/lineage overlap, provisional/unknown
  accounting, signed replay, factorial and Pareto arithmetic. Caller-
  certified identities are not independently authenticated provenance.

Per-test JSONL journals, suite logs, result diagnostics, seed/fixture plans,
dependency versions, and SHA-256 hashes accompany the summary. Failed
subprocesses, missing/malformed results and timeouts are not treated as
passes; the remaining suites continue. A pass permits a next research gate,
not deployment. A failure calls for diagnosis, then advance/simplify/park;
do not change the frozen code or weaken a test merely to obtain a pass.

## Next strength gates (specification only)

Report these as separate gates: correctness, independent decision benefit,
actual resource cost, competitive performance. No game or training starts
from this runner.

| Experiment | Controls | Required evidence |
|---|---|---|
| POL | baseline ordering; Magnitude; POL; Magnitude + POL | consequential qualified sibling rank, top-k recovery, regressions, whole candidate-scoring overhead |
| ACQ | uniform/random sampling, fixed tiers, simple escalation | qualified distinct evidence per million actual teacher nodes; coverage and audit uncertainty; independent downstream learning gain |
| VOC | matched-budget restart; uninterrupted search as separate control | signed gain, harmful/neutral/unresolved decisions, actual nodes/time and displaced computation |
| RISK + VOC | ungated VOC; risk-gated VOC | incremental value, missed opportunities, false interventions |
| ISA / COMP | ordinary factorization/product pooling and equal-resource neural controls | numerical fidelity, resident bytes, bandwidth and measured native latency |

Use calibrated outcome utility where available; CP is only a referee-relative
proxy. Consequence-weighted and unweighted results must both be reported.
Report mean signed decision gain, gain per declared resource, and factorial
interaction contrasts on a common utility scale. Do not divide by zero
incremental costs or treat correlated siblings as independent. Freeze utility,
model and acceptance thresholds on development data; confirm on independent
root/game/opening lineages. Then use fixed 100K nodes, 10+0.1s, 60+0.6s,
and actual mobile budgets, with fresh paired openings and separate authorization.
No Elo inference from the synthetic fixtures.
