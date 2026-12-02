# Stockfish2LOBE dual-axis engineering program

Owner-authorized development; research branch only. Improve equal-time decision quality via (1) measured throughput and (2) measured selectivity. No new rules, production changes, automated tournaments or arbitrary coefficient sweeps.

## Controls
S000 pristine source: 99cbdc174bba11581872255d325dc29d6fdb663b; upstream edb0d9db6731067ec50ce619ff372b463bc4dd5d. Original source, network and compiler identity, 1 thread/32 MiB initial. Build and runtime parity still pending. Each feature independently reversible and initially disabled. Native source paths below are relative to engine/src.

| ID | Target | Contract |
|---|---|---|
| S016 RFC | nnue/nnue_accumulator.cpp and .h | exact integer parity; profile first |
| S017 FLA | forward/backward accumulator propagation | exact parity; include sibling rematerialization |
| S018 TT-U | tt.cpp, tt.h, search.cpp | unchanged bound semantics; equal memory |
| S019 SCR | search.cpp, search.h | causal intervention benefit at equal total nodes |
| S020 SANI-POL | movepick.cpp, root search | preserve native stage membership, legal filters |
| S021 FORGE-MT | NNUE training/export | matched deployed architecture |

## Measurement
S000 -> standalone arithmetic -> native build/perft/disabled parity -> actual cycle/cache profiles -> independent cold 50K/100K/200K/300K/500K sweeps and separate uninterrupted traces -> qualified free/forced D26/D28/D30 reference -> fresh reversed-color paired matches at fixed nodes and equal time -> ARM64 device qualification. Preserve bounds, incomplete grades, mate/TB outcomes and overshoot separately. D30 is a fallible reference, not proof. Record first visit, first sampled qualified choice, sustained sampled choice, later regressions, regret and actual node/time costs. Only after isolated validation test component interactions.

Sources: main researchII1-6.md, researchII7-12.md, researchII13-16.md, planresearchII, e18.md, research/engine/experiments/SANI/native/README.md. Reuse F003/F004 and existing arena. See individual specifications.
