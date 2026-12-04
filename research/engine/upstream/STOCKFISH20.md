# Stockfish 20 development references — 2026-12-04

Two unmodified upstream source snapshots are pinned as separate Git submodules. The original stockfish submodule is unchanged (Stockfish 19, edb0d9db6731067ec50ce619ff372b463bc4dd5d). These additions are not a replacement for the S000 binary or any ongoing match configuration.

| Reference | Commit | Default NNUE |
|---|---|---|
| SF20-LICHESS | 1c6f497afc176044b2feca9ce74a7bdce9e7e0cb | nn-bddd9d57eb87.nnue |
| SF20-DEV-20261130 | 96b1f64ec4b4bf725e6e5443fe99d14bac003f81 | nn-cffaa7088d7d.nnue |

Lichess identifies its 132 MB option as Stockfish 20 dev and links directly to the November 21 upstream revision: https://github.com/lichess-org/lila/blob/master/ui/lib/src/ceval/engines/engines.ts and https://github.com/lichess-org/stockfish-web#sf_dev-stockfish-dev-20261121-1c6f497a. Native sources are used here, not the browser WASM patches.

The official upstream master head returned on 2026-12-04 was the November 30 revision, whose commit reports Bench: 1473344. See https://github.com/official-stockfish/Stockfish/commit/96b1f64ec4b4bf725e6e5443fe99d14bac003f81 and https://github.com/official-stockfish/Stockfish/releases/tag/stockfish-dev-20261130-96b1f64e. These are development snapshots, not a final Stockfish 20 release.

## Fetch source

From the LOBE root:
```powershell
git submodule update --init -- research/engine/upstream/stockfish20-lichess research/engine/upstream/stockfish20-dev-20261130
```

Build each native engine using the pinned source's own build instructions and appropriate architecture. The Makefile downloads its required network. Verify the network SHA-256 prefix against the filename, record full hash and executable SHA-256, compiler, architecture, build flags, UCI identity and bench result. No binaries or network files are committed here. The official Windows x86-64 universal release is also available at https://github.com/official-stockfish/Stockfish/releases/download/stockfish-dev-20261130-96b1f64e/stockfish-windows-x86-64-universal.zip.

## Competitive recommendation

1. Finish existing frozen S000 experiments unchanged; do not pool results against different opponents.
2. Measure the new native reference against S000 at the existing node budget and separately at equal time, with paired fresh openings, matched options and hardware. A larger network does not establish a strength or speed improvement by itself.
3. Port promising LOBE mechanisms to the pinned November 30 source, adapting to the actual native search and network interfaces. Verify OFF parity against that new baseline; compare the patched engine against its own unmodified parent.
4. For external competitive validation, test frozen LOBE champions against the newer reference; retain Lichess's November 21 snapshot if exact comparison with its upstream revision is useful. Native and WASM execution are not assumed identical.
5. Keep new experiments separately named and logged. No changes to current RD-002 or CONF-A runners are made by this import.

Status: source pins only; builds, net downloads, benchmark reproduction and games have not been executed.
