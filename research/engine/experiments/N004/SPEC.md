# N004 — matched learning foundation

Optimizer and synthetic tests only; no automatic training, dataset acceptance
or model export. N003 calibration roots cannot be independent confirmation.
Freeze a calibrated acceptance rule and separate training and evaluation
games before running a fit. Adapt the N002 SmallNet dataset/export/parity
functions in the next integration, including native static parity.

Three arms share final 1024 output weights, initialization, data, 64 steps,
learning rate .08, temperature 50cp, max four steps of weight movement,
integer-forward proxy and .01 L2 drift penalty. Parameters inherited from
N002 guarded pilot, not optimized. Value loss is root-balanced Huber. Ranking
uses root-balanced logistic loss; efficiency arm divides each consequence
weight by its root's eligible pair count, then normalizes globally:
q_i = (w_i / n_root(i)) / sum_j(w_j / n_root(j)).
Uniform ranking uses w_i = 1 and therefore equal total mass per root.
Efficiency ranking gives each root total mass proportional to its mean
consequence weight, not its number of pairs. This preserves cost differences
even across singleton-pair roots. Constant weights reduce to uniform ranking.
Value loss remains equal-root balanced. Unknown efficiency pairs must
be excluded from BOTH rank arms before building a common dataset; no zero
imputation. The optimizer enforces common eligible inputs even for value-only.
All holdout search metrics and model export remain separate integration work.

Run: python -m unittest discover -s research/engine/experiments/N004 -p test_optimizer.py

## Calibration follow-through

N003 is unchanged. Multiple tier estimates of one child are not independent
training examples; select one accepted target per distinct child identity
and account for repeated or transposed positions before splitting. Report
single-candidate roots and eligible sibling-pair yields from saved records.
Alternative nomination is deferred to a separately frozen training-data
protocol; do not alter the ongoing N003 calibration. Before training, report
root-weight distributions and the number of roots/pairs affected by weighting.
Synthetic tests cover singleton roots, pair multiplicity, uniform-weight
identity and an actual nonzero efficiency update under opposing gradients.
