# S004 — Correction intelligence

Measure residual error after native correction history, not just raw NNUE error. Train a bounded offline residual on independently qualified games with grouped holdout. Freeze weights during matches; prevent stale transposition data on evaluator changes. Status: planned.
