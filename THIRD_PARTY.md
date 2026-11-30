# Third-party inventory

The starter shell uses standard browser and Node.js APIs and declares no npm dependencies. It does not bundle Stockfish, chess.js, LobbyChess assets or tournament data.

Before integrating a dependency, record its name, exact version or commit, source, license, notices, distribution obligations and the product surface that uses it.

Required review before release: Stockfish and its chosen distribution, chess rules/UI libraries, piece artwork, fonts/audio, tournament data and any native wrapper/plugins. This file is an inventory starting point, not a licensing clearance.

## Owner artwork reuse (2026-11-30)
The private preview now bundles the twelve LobbyChess SVG pieces, copied unchanged from `13ca23961c4324ccdc2916c0690813006600ca23`. The original inventory statement above describes the first scaffold; this entry supersedes it for piece assets. See [asset provenance](app/assets/chesspieces/README.md). No engine or third-party board library was added. Confirm commercial distribution rights before release.

## Chess rules library
Copied chess.js 0.10.3 from LobbyChess `static/js/chess.min.js` at commit `13ca23961c4324ccdc2916c0690813006600ca23`, blob `ed78b9bc5861fbe51d4a2d602bc735522c228b50`, unchanged as `app/vendor/chess.cjs`. BSD-2-Clause license text from the [upstream v0.10.3 license](https://github.com/jhlywa/chess.js/blob/v0.10.3/LICENSE) is included alongside the file. Source version is recorded in LobbyChess frontend dependency inventory. No Stockfish runtime is bundled. Verify the full distribution notice inventory before release.

## Local Stockfish prototype
- Existing `engine-adapter.js` copied from LobbyChess commit `13ca23961c4324ccdc2916c0690813006600ca23`, blob `51b45137d2253508354429eeae0656263122a5e2`.
- `scripts/fetch_engine.py` copied from The Game's pinned installer, blob `f3aa3ccc9825e8f48cc48b3d5f51e47177e6717e` (invoke with app/engine). Stockfish-web 0.5.0, Stockfish 19 smallnet, network nn-61e7af4bb97d.nnue. Both archives are hash checked; LICENSE is fetched with the engine.
- Engine source: https://github.com/lichess-org/stockfish-web (AGPL-3.0-or-later). This is a private development integration. Distribution, corresponding source, notices and App Store compatibility must be reviewed before release.
