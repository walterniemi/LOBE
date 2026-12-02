# Concurrent LobbyChess review queue

Standalone sidecar, not a tournament modification. Reads only the runner's
accepted pair receipts and the exact hash-verified PGNs. No opening selection,
no builds, no reruns of competitive games. Four workers maximum, one Stockfish
thread per worker, 128 MiB hash each, D16 / 1M nodes per position by default,
12 positions per work quantum, earliest games first. Reuses the pinned LobbyChess grading adapter.
Preserves checkpoints, reports failed work, archives a cumulative summary.
Uses the network and baseline binary from the frozen tournament plan.

**Important scientific qualification:** four extra CPU-bound searches can affect
timed tournament performance even with below-normal Windows priority. Do not
mix live and non-live results without recording that condition. Prefer a separate
analysis computer, or start with offline mode for this already-running study.
Live mode requires at least workers+4 reported logical CPUs; this is not a
guarantee of physical-core or memory/thermal isolation. No automatic affinity
changes. Do not run builds or other research or review processes at the same time. The builder and tournament share the same lock label; the live sidecar cannot distinguish them by that label.

From the separate review worktree, preview (checks dependencies, no engine):

    py -3 -u research/engine/game_review/review_queue.py --workers 4

Explicitly authorize simultaneous analysis:

    py -3 -u research/engine/game_review/review_queue.py --run --allow-live --workers 4 --batch-seconds 240

Repeat to resume; omit --allow-live to run after the tournament, with the global
Arena lock. A soft deadline stops new position admissions, then waits for
in-flight positions and report/ZIP writes. It is not a hard process deadline.
STOP in the review output folder stops review admission, not competitive play.
Remove that STOP only when ready to resume. Do not delete a live queue lock (Arena/runs/.review-queue.lock).
A stale lock after an abnormal process exit requires manual verification first.

Each game uses its immutable pair PGN and ordinal. Each position is analyzed
once per frozen review profile; inexact/node-capped results remain unqualified,
not automatically retried. D30 with a different cap is a different profile.
No human Game Rating, no master book or independently verified special badges.
No Windows/native run or regression suite was executed when adding this sidecar.
