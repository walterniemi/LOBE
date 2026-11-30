# Roadmap
- E000: frozen baseline; native smoke passed.
- E001: A/A paired short-time arena; 40 games archived.
- E002: optional PGO build comparison; use matched builds thereafter.
- F001: mine PGN and reconstruct exact positions; starter analyzer supplied.
- F002: fixed-budget baseline and candidate comparison; starter runner supplied.
- F003: trace a focused root/reply line in a separate diagnostic build.
- F004: use a frozen common referee with matched forced-root searches.
- E010: [additive and interaction pawn-ordering trials](experiments/E010/SPEC.md), with a fixed discovery screen.
- E020: [QIMO ablation](experiments/E020/SPEC.md); six isolated patches and a seven-configuration truth-table test; full engine tests pending.
- E017: [collect shallow search trajectories](experiments/E017/SPEC.md) now. Deep evaluation loss is the offline target. Evaluate E018 intervention value separately.
- E004-A: standalone promotion priority remains a possible single-feature comparison.
- E003: threat persistence memory, including the proposed E013 decay variant.
- E005: adaptive late move reductions.
- E006: counterfactual threat verification.
- E007: evaluation correction adaptation.
- E008: transposition memory efficiency.
- E009: short-budget search optimization.

See [protocol](EXPERIMENT_PROTOCOL.md), [case file](case_files/CF001-threat-rediscovery.md), [evidence](evidence/README.md), [tools](forensics/README.md), and [experiment specifications](experiments/README.md). All E003–E009 are unimplemented hypotheses. +10–25 Elo is a target, +50 a stretch, not a prediction. Christmas 2026 is aspirational.

Keep original submodule untouched. Candidate work should use a separate local worktree from the upstream pin or a separately approved fork, with reviewable patches tracked here. Never push to official Stockfish. Combine only independently supported changes and retest.

E012 tactical relationship labels can be explored offline with Visual Why. E014 entropy and E015 tactical-field models are deferred.
