# ACQ-003 — prospective frozen depth-24 teacher screening

Twelve unused roots, three/category, selected from the remaining 64
of the pinned N003-C pool. Exclude completed C/D, ACQ-002A and
ACQ-002B roots by game and normalized root board. No opening-family
independence claim. Freeze depth 24 from the historical observations;
never tune it on this cohort. Three root-level audits preassigned by
a separate seeded hash rank, nominal 3/12 inclusion. Restore all
deferred siblings on those roots; the same audit roots for both policies.

Shared candidate frame: 50K free full engine + 10K restricted excluding
free winner, then 1M forced per candidate, 1t/32MiB. No-pair roots not
replaced. All deep actions cold 30M D30 4t/512MiB. Three independently
executed primary arms: fixed both, harder-first (ACQ-002B rule),
depth-select (buy each candidate with reported cheap depth >=24).
Nested audited versions of each selective arm buy deferred candidates
only on the preassigned audit roots. Unknown cheap depth goes to
exploration, not to exploitation. No automatic escalation or tuning.
Rotate/reverse primary arm execution order by root. Charge shared work
once in actual spend; nested arms include their parent work in standalone
cost. Nominal maximum 182.06M/root, 2.18472B full cohort; charge overshoot.

Qualification unchanged: exact aligned D26/28/30 CP with same sign
and >=25 cp separation at every checkpoint. Track fixed-arm depth
confusion, same/extra/missed/opposite pair directions, exact D30 labels,
nonterminal/noncheck child eligibility, distinct normalized boards and
fixed-label identities retained. Preserve each exact D30 label's three
checkpoint scores and range (null if any missing), count ranges >50 cp.
No training acceptance, true convergence, correctability, or Elo claim.
Four-thread searches can vary. Audit variants share their parent searches.

From original research checkout, no simultaneous engine jobs:

    py -3 -m unittest discover -s research/engine/experiments/ACQ003 -p test_depth_policy.py
    py -3 -u research/engine/experiments/ACQ003/run_acq003.py
    py -3 -u research/engine/experiments/ACQ003/run_acq003.py --run

Default 12 NEW roots. Optional --roots 1..12, --archive, --prior,
--prior-b exact archived bytes at alternate paths, --stop-file checked
between roots. Preview no writes/searches. Root results atomic and
cumulative acq003 ZIP in Arena/runs. Interrupted incomplete root may be
repeated and its abandoned cost not included. No engine patch or training.
