# Roadmap
- E000: frozen baseline; native smoke passed.
- E001: A/A paired short-time arena; 40 games archived.
- E002: optional PGO build comparison; use matched builds thereafter.
- F001: mine PGN and reconstruct exact positions; starter analyzer supplied.
- F002: fixed-budget baseline and candidate comparison; starter runner supplied.
- E004-A: promotion move ordering, first proposed C++ change after instrumentation.
- E003: threat persistence memory.
- E005: adaptive late move reductions.
- E006: counterfactual threat verification.
- E007: evaluation correction adaptation.
- E008: transposition memory efficiency.
- E009: short-budget search optimization.

See [protocol](EXPERIMENT_PROTOCOL.md), [case file](case_files/CF001-threat-rediscovery.md), [evidence](evidence/README.md), [tools](forensics/README.md), and [experiment specifications](experiments/README.md). All E003–E009 are unimplemented hypotheses. +10–25 Elo is a target, +50 a stretch, not a prediction. Christmas 2026 is aspirational.

Keep original submodule untouched. Candidate work should use a separate local worktree from the upstream pin or a separately approved fork, with reviewable patches tracked here. Never push to official Stockfish. Combine only independently supported changes and retest.
