# QUANTUM I — LobbyChess production-style game review

Four independent Stockfish 19 referee workers, D15 MultiPV2, D20 MultiPV2 Great verification, 1 thread and 16 MiB hash each. No node cap. The pinned original classifier, opening-book JS, accuracy and V3 Game Rating curve are used. Ratings have the original human-calibrated 3000 ceiling, minimum contested move count, turning-blunder and result cap. For FEN starts (which the production site does not rate), the adapter uses the real initial score, actual mover and PGN fullmove number. These are descriptive Game Ratings, not engine Elo. Fresh hash per position for restart consistency differs from the shared website engine. Missing or unqualified positions never get fabricated values; whole-game rating requires all qualified positions. Great verification unavailable is marked explicitly. No separate Legendary verification.

Requires Node.js, python-chess, existing clean Stockfish19 matched build, and the exact source checkout of LobbyChess at 13ca23961c4324ccdc2916c0690813006600ca23, with chess.min.js and opening_book.8fa1135a.js. Source hashes checked in preview. Use --chess-js to point to the pinned local checkout. No competitive games launched.

From LOBE-Review:
    py -3 -u research/engine/game_review/review_queue.py --workers 4 --chess-js ../LobbyChess-Review-Source/static/js/chess.min.js
    py -3 -u research/engine/game_review/review_queue.py --run --workers 4 --batch-seconds 240 --chess-js ../LobbyChess-Review-Source/static/js/chess.min.js

Repeat exact run command to resume. Four workers take one accepted game each, completing it before taking another unless the batch expires. Soft deadline, not hard cancellation. Output under sibling LOBE-Arena/game-reviews/quantum-four-study-v1-lobbychess-d15-d20-v2. Per-game JSON, position checkpoints, Great checks, cumulative engine-vs-SF rating/accuracy summary, ZIP archive. STOP in output folder stops new work. Do not run other workloads. Live mode exists for legacy accepted pairs only; future four-game FIFO architecture is a separate task. No actual engine or Windows regression tests performed during port.
