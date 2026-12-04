# LOBE final quartet — initial research implementation

Pinned baseline 99cbdc174bba11581872255d325dc29d6fdb663b, same NNUE as RAE/NEXUS. Parent 6ad8c418998f2e1058944a59f19cdbcefe3f8948 retains all six tournament archives. No earlier engine is changed. All four candidates are independent modifications of baseline, not accumulated upgrades.

| Arm | Intervention |
|---|---|
| 13 TRINITY | DEFER geometric capture ordering + one additional quiet opportunity at near-alpha non-improving eligible nodes + Gen2 DISSENT relief. Do not apply relief to candidates past the native cutoff when reserve is open. Mask 1/2/4 enables each component separately; mask 7 full. Reserve uses the common eligibility predicate even without DEFER enabled. |
| 14 GRADIENT | Gen2 DISSENT eligibility unchanged; Q10 normalized disagreement times agreement, 256–1024 reduction-unit budget; only restore one ply at actual integer boundary. |
| 15 SENTINEL | At native move-count cutoff, conditionally reserve 1–2 extra opportunities using TT capture, near-alpha static evaluation, and agreeing positive continuation against negative general history. Other pruning remains intact. |
| 16 PRISM | Native quiet ordering plus a bounded conditional coefficient transfer from general to mean recent continuation evidence. No changes to history updates, capture ordering, or reduction. |

Normalize g=G*1024/7183, c_i=C_i*1024/30000; A=1024-|c0-c1|/2, D=max(0,(c0+c1)/2-g), omega=A*D/(512+D), integer truncation. Magnitude is a heuristic, not calibrated reliability. GRADIENT relief=256+768*omega/1024. PRISM bonus=omega*((C0+C1)/2-G)/2048. No floating point in hot paths. Neither raw history score nor agreement is a probability.

## Build / gates

Use build.py with a new external output, exact pinned network, and existing Windows compiler environment. --ablation builds all 8 TRINITY masks (7 is the main arm); mask zero must match baseline bench trace. --audit produces diagnostic binaries; never race for Elo/NPS. Audit counters are thread-local cumulative process totals emitted on normal thread exit to stderr (single thread recommended). Eligibility is not activation; protected_nodes measures total reduced-search work, not incremental causal cost. Reserve counters count candidate opportunities, not proof of extra searched quiets. Reduced fail-high/beta counters reflect the initial reduced search, not eventual move choice. No claim of best-move promotion or counterfactual node cost. Compare audit vs non-audit fixed-node bench before using diagnostics. No online parameter tuning.

Build gate: exact committed patch contents, isolated Git apply/reverse/reapply hashes, unchanged patched sources after compilation, pinned net, perft4 split parity, per-position 100K direct search signatures. Identical nonzero arm warns rather than proves inactivity. Tests run on user's machine; no compile or benchmark was run by the connector.

## Experiment protocol

Freeze existing DISSENT/CONTEXT Gen2 binaries for 1000-game validation; separate experiment from this quartet. Start this quartet with 40 color-reversed opening pairs per arm, then fresh 500 pairs per surviving arm, 100K nodes, 1 thread, 32 MiB hash; 500K/1M and equal movetime follow on predeclared matched cohorts. Record complete-pair pentanomial and bootstrap intervals. All factorial arms share exactly the same openings, compare main and interaction effects on paired scores; mask zero checks parity. Do not select winner and claim confirmatory significance on same data. New designs are experimental and uncompiled at commit time.

## Arena

`arena.py` is a self-contained native UCI match runner using python-chess (not fastchess; avoid pooling its timing measurements with the old runner). It uses the same fixed-node/one-thread/hash design and draws at 300 plies, with automatic claimable-draw adjudication via python-chess. Select --ms for equal movetime. Pass an EPD book to deterministically sample --pairs roots or a frozen JSON openings array containing exactly that many unique roots. Same roots and reversed colors for every arm. For example from repo root:

```powershell
py -3 -u .\\Stockfish2LOBE\\experiments\\FINAL-QUARTET\\arena.py --build "..\\LOBE-Arena\\final-quartet-build-v1" --openings "..\\LOBE-Arena\\UHO_Lichess_4852_v1.epd" --out "..\\LOBE-Arena\\final-quartet-100k-v1" --pairs 40 --nodes 100000 --workers 6
```

Use actual EPD location. Resume the same command with --retry-failed if needed; accepted per-game receipts verify telemetry and PGN hashes on resume. Ctrl+C drains active workers; a STOP file stops scheduling. Remove STOP before resuming. Use separate --out for larger cohorts and budgets. Reuse the generated cohort.json for equal-time comparison. --arms selects subsets; ablation uses TRINITY-MASK-0 through -6 plus LOBE-13-TRINITY. The arena implementation is new and must pass a two-pair pilot before use for statistical inference. Timing uses reported engine time (wall time fallback), not pure matched-position overhead.
