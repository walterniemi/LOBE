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
uses root-balanced logistic loss; efficiency arm replaces uniform within-root
pair weights with consequence weights normalized within each root. A root's
total pair mass is equal across ranking arms. Unknown efficiency pairs must
be excluded from BOTH rank arms before building a common dataset; no zero
imputation. The optimizer enforces common eligible inputs even for value-only.
All holdout search metrics and model export remain separate integration work.

Run: python -m unittest discover -s research/engine/experiments/N004 -p test_optimizer.py
