# E000 — Official Stockfish 19

The baseline is the **official** release, not the Lichess smallnet browser build used by the existing app. Release: https://github.com/official-stockfish/Stockfish/releases/tag/sf_19

Pinned commit: `edb0d9db6731067ec50ce619ff372b463bc4dd5d`.

## 1. Obtain the source (from LOBE root)

```sh
git submodule update --init -- research/engine/upstream/stockfish
git -C research/engine/upstream/stockfish rev-parse HEAD
git -C research/engine/upstream/stockfish status --short --untracked-files=no
```

HEAD must match the pin; tracked source must be clean. The submodule contains the original license and authors list. Do not use a floating master checkout. The source is not copied into the application, and this does not replace the existing browser engine.

## 2. Native build

Use a C++17-capable toolchain, GNU make and Git. On Windows use an appropriate MSYS2/MinGW environment (not bare PowerShell for make); on macOS use Xcode command line tools and make; on Linux use a supported C++ toolchain. Review upstream build help first.

```sh
cd research/engine/upstream/stockfish/src
make help
make -j2 build ARCH=native
```

On macOS, specify `COMP=clang` if appropriate. Build may download the required official NNUE net; retain its identity in the report. This conservative two-job build is a proposed local build, not an executed build or timing promise. Do not run profile builds or long match batches until approved. Native executable is normally stockfish or stockfish.exe.

## 3. Run correctness smoke

From LOBE root (Python 3.9+):

```sh
python research/engine/e000.py --engine research/engine/upstream/stockfish/src/stockfish --build-command "make -j2 build ARCH=native"
```

Use `stockfish.exe` on Windows. The runner uses UCI and bounded subprocess timeouts, checks source pin and tracked cleanliness, checks starting-position and Kiwipete perft counts and captures a small fixed-depth upstream benchmark with one thread, 32 MiB hash and depth 8. It writes a JSON report to research/engine/results/e000.json (ignored). It does not run a match tournament, edit engine code, install dependencies or upload data.

Read report and raw outputs before claiming results. The executable hash records the tested binary; a clean checkout alone cannot prove it was built from that source. Record compiler flags and confirm the network identity. For a reproducibility check repeat the run on the same machine and compare node count, not wall-clock equality. Native vs WASM results are separate baselines.

## 4. C++ reading order

1. src/main.cpp: entry point, namespaces, initialization, smart pointers, command loop.
2. src/types.h: integer aliases, enums, move and square types.
3. src/bitboard.h and src/attacks.h: 64-bit board sets and attacks.
4. src/position.h and src/position.cpp: state, make/unmake, FEN.
5. src/movegen.cpp and src/perft.h: legal move traversal.
6. src/uci.cpp, src/engine.cpp: command parsing and engine coordination.
7. src/search.h and src/search.cpp: recursive search, Skill, candidate choice.

See CHARTER.md and lesson-01.md. E000 has no source modifications. Official WASM targets are in the upstream Makefile; iOS browser compatibility is unverified. GPL obligations apply to derivative engine distribution.
