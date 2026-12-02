# OCTET — distinct native architectures, wave 1

**Engine construction precedes matches.** The legacy pawn-coefficient registry and QUANTUM PGN harness remain historical experiments, not the next-generation engines.

| ID | Native insertion point | Core mechanism |
|---|---|---|
| QREL-1 | movepick.cpp | Signed marginal knight relationships |
| KCHECK-1 | search.cpp | One-shot root LMR relief |
| SRISK-1 | evaluate.cpp | Bounded symmetric exposure residual |

All three are independent alternative patches against the same upstream revision edb0d9db6731067ec50ce619ff372b463bc4dd5d. Each implements a different decision path, not just a coefficient change. All use native UCI. Only unmodified Stockfish is the competitive opponent; other variants are scientific ablations, not opponents. No PGN or teacher search required for construction.

Run from OCTET checkout:

```powershell
py -3 engines/native/prepare_native.py
py -3 engines/native/prepare_native.py quantum --upstream ../LOBE/research/engine/upstream/stockfish --prepare
py -3 engines/native/prepare_native.py kraken --upstream ../LOBE/research/engine/upstream/stockfish --prepare
py -3 engines/native/prepare_native.py sentinel --upstream ../LOBE/research/engine/upstream/stockfish --prepare
```

Adjust upstream path to actual local initialized Stockfish repository. No downloads or build launched by preparation. Each new source worktree is in sibling LOBE-Arena/octet-native-sources. The pinned Stockfish exposes a single EvalFile (not EvalFileSmall). Copy the verified existing full NNUE into each src directory before using the established local MSYS2 UCRT64 build, `make -j2 build ARCH=native COMP=mingw`, or the same known baseline compiler/flags. Do not overwrite frozen Stockfish.

Before play: standalone policy test (`g++ -std=c++17 -Wall -Wextra -Werror engines/native/test_policy.cpp -o policy-test` then run it), native build, starting-position perft 1–4 and Kiwipete 3, UCI legality/stop/time controls, verify exact full NNUE and compiler parity, measure activation and runtime. Native kernel tests do not establish integrated strength. After validation use 10+0.1, 1 thread, Hash32, paired fresh openings and two/four workers, only Stockfish opponent. D30 is subsequent forensic analysis, not an engine dependency. No automatic tournament or training. Build/source status and all heuristics are experimental.

QREL-1 and SRISK-1 are manually specified initial models, not learned from teacher labels. KCHECK-1 spends ordinary search budget and is a different selective-search hypothesis from E018. Existing TT/reduction interactions require native validation. No evidence of stronger chess yet.
