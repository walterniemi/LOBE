# LobbyChess review for LOBE-Arena

Source: [LobbyChess production review at 13ca23961c4324ccdc2916c0690813006600ca23](https://github.com/walterniemi/lobbychess/tree/13ca23961c4324ccdc2916c0690813006600ca23). The classifier, classifier fixtures and GameScore model are copied verbatim, pinned in provenance.json. The original Python analyzer uses a local HTTP server; this adaptation uses python-chess UCI directly and requires no web service. The existing LobbyChess chess.min.js dependency is loaded from a local checkout and checked against the original Git blob; no duplicate third-party minified distribution without its license notice.

**Separate branch/worktree, after tournament finishes.** No changes to the current QUANTUM runner or any native engine. Shared Arena lock prevents overlapping cooperating jobs. One game and one independent Stockfish referee at a time; default D16 MultiPV2, one million nodes per position, max 12 new positions per invocation. A node-capped/inexact result is recorded but not graded; change depth/cap only in a fresh output. Each position is saved before moving on. A position search may still exceed the nominal node limit due to native stop granularity. No automatic retries or background jobs.

PowerShell (from a separate LOBE review checkout):

```powershell
py -3 -u research/engine/game_review/analyze_game.py --pgn ../LOBE-Arena/quantum-four-study-v1/variants/QREL-1/games.pgn --game 1
py -3 -u research/engine/game_review/analyze_game.py --pgn ../LOBE-Arena/quantum-four-study-v1/variants/QREL-1/games.pgn --game 1 --run
```

Default referee is the validated clean Stockfish19 matched build, default NNUE its copied verified network. Use --chess-js if local LobbyChess is elsewhere. Requires Node.js already installed and python-chess. No installs. Repeat the run command for remaining positions. Source PGN must remain immutable; wait for the tournament to finish or copy a completed PGN into a separate evidence file before review. The original JS fixture suite can be run by making the pinned chess.min.js available beside the vendored fixture in a scratch directory.

Report: original LobbyChess objective grades, signed/clipped CPL, provisional/reconciled special badges and reasons, raw uncapped CP changes, SAN/UCI, before/after FEN, MultiPV lines, actual played rank within available PVs, search nodes/depth/status and original match comments. Accuracy and phase accuracy use the original win-percentage and volatility-weighted formulas with a measured starting evaluation and explicit color (including Black-start FEN). Whole-game accuracy withheld until all position evaluations qualify. No fabricated scores for gaps. The master opening-book lookup and separate Great/Brilliant/Legendary verification are not included; badges remain provisional research annotations, not identical to the fully verified site. Human Game Rating omitted: its classical human calibration and nominal start assumptions do not justify an engine Elo estimate. The original classifier's clipped CPL differs from uncapped research CPL. Free-root before/after D16 is exploratory and not equivalent to independent same-root forced D30 grading; preserve F004 for that.

No actual engine runs, Node fixtures or Windows integration tests were performed during this port. Review source and validate locally on one completed game before using as a research instrument.
