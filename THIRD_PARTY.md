# Third-party inventory

The starter shell uses standard browser and Node.js APIs and declares no npm dependencies. It does not bundle Stockfish, chess.js, LobbyChess assets or tournament data.

Before integrating a dependency, record its name, exact version or commit, source, license, notices, distribution obligations and the product surface that uses it.

Required review before release: Stockfish and its chosen distribution, chess rules/UI libraries, piece artwork, fonts/audio, tournament data and any native wrapper/plugins. This file is an inventory starting point, not a licensing clearance.

## Owner artwork reuse (2026-11-30)
The private preview now bundles the twelve LobbyChess SVG pieces, copied unchanged from `13ca23961c4324ccdc2916c0690813006600ca23`. The original inventory statement above describes the first scaffold; this entry supersedes it for piece assets. See [asset provenance](app/assets/chesspieces/README.md). No engine or third-party board library was added. Confirm commercial distribution rights before release.
