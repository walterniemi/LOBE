# E025-B browser pilot (research only)

No production changes. The existing adapter wraps a **singleton** WASM engine, so do not construct concurrent wrappers or restart a failed session without reloading. This uses one serialized handle and complete startpos history. Explicit game/context identifiers and exactly two additional plies define same-side continuation; undo, divergence, same-position repeat and changed context reset conservatively. Call invalidate on external lifecycle changes; an in-flight search drains its bestmove but rejects the stale result. Worker error/timeout permanently poisons this session. This is a strict replay policy, not the eventual app API. The caller owns game/puzzle/configuration identifiers and legal game history; the research session validates UCI syntax, not chess legality.

From repository root, after pulling the research branch:

    node --test research/engine/experiments/E025/browser/session.test.mjs research/engine/experiments/E025/browser/stress.test.mjs
    node research/engine/experiments/E025/browser/serve.mjs

Open http://127.0.0.1:8852 on the same computer. Use existing app engine assets (if missing, use the repository's documented fetch-engine setup). Do not run another engine or benchmark simultaneously. Select the original local research/engine/results/e025-referee-positions.jsonl. Run once, keep tab foreground, export the settings-labelled JSONL archive. Reload after any error, and export partial logs. Server binds to loopback only; iPhone tests need a separate secure, isolated hosting plan and are not authorized by this pilot.

20 fresh fixed-node checks (10 pairs), then 180 timed searches (10 games x 6 decisions x 3 conditions). Conditions run serially in rotated game blocks, each block starts fresh; all receive the recorded human histories, not the predicted moves. Cold and warm fixed searches request the selected 50, 100 or 200ms; adaptive uses the shared host deadline (default 220ms) minus elapsed preparation/queue time and 5ms reserve, capped at 2000ms. 220ms is a provisional cold-latency envelope, not a hard deadline; all three are measured against it. No extra search if remaining budget is below 50ms. No runtime guarantee: worker scheduling can overrun. Startup/configuration is excluded from the experiment; first decision in each block includes reset. Archive raw UCI reports and host timings, including any tab visibility transitions; skip comparisons for non-ok results and report them explicitly. Fixed-node gates test reset consistency, not efficacy of warm-state retention.

Native and WASM use different NNUE networks; do not compare score or speed directly. This is a development pilot on already-inspected games, not evidence of strength or mobile performance. Before advancement, repeat with rotated order across independent runs, verify actual browser asset hashes, use a fresh holdout and compare move quality at a common external referee. No automatic referee runs. Adaptive budget is a prototype, not a deployment policy.

Local Node tests and browser execution required before claiming validation.

## Bounded follow-up (schema v2)

Finish the tight 200/206/2 pilot first (fixed budget / shared deadline / reserve in ms). Then, if useful, run 100/110/4 and 50/60/4 with order offset 1; each still has 20 gates and 180 timed searches. These deadlines/reserves are provisional, not device guarantees. If an adaptive request cannot receive at least 50ms it is recorded as insufficient_budget, not silently omitted or forced to overrun. Report those counts separately. Do not run all reserve combinations by default. Offset 0 preserves the prior order. The pilot aborts on visibility change, including starting hidden: pending results are invalidated and no further search is scheduled. Reload and export partial logs. This intentionally sacrifices availability for clean foreground measurements. It is not a production suspend/resume implementation.

The additional stress suite uses a simulated UCI transport and a legal opening line, covering 100 queued full-history requests (10 games x 10 same-side positions), identical openings with new IDs, multi-ply undo, divergent histories, puzzle/context switches, actual error callback, obsolete results, visibility invalidation and insufficient adaptive budget. Mock tests verify session behavior, not actual browser scheduling, chess-engine internals or iPhone safety. No new C++ or app changes.

## One-click desktop automation

From Windows Explorer double-click `RUN_E025.bat` (in this directory), or from the repository root run:

    & "research/engine/experiments/E025/browser/RUN_E025.bat"

Optional `--random` shuffles the three planned pilots with a recorded seed. Default runs incremental 50, 100, 200 ms. No manual browser, file picker or export required. The runner tests the lifecycle suite first, locates the existing corpus and engine assets, hashes inputs, installs pinned playwright-core into ignored results on first use if missing (npm/network required only for that setup), and launches installed Edge or Chrome headless. It starts a private loopback server on a free port, creates a fresh browser context per pilot, runs serially, logs progress and closes the browser/server. No browser download, no production dependencies, no automatic Git pull or tournaments. If an old benchmark is running, finish it first.

Upload the single timestamped `research/engine/results/e025-auto-*.jsonl` archive, including partial archives on failure. It contains regression output, input hashes, exact settings/order, browser version, every raw pilot record, and completion/error status. 600 searches maximum (60 fixed-node gates + 540 timed searches), five-minute wall cap per pilot; abort on failed gates/tests or browser error. A lock prevents overlapping automation runs; after forced termination remove a stale lock only after confirming no automation is running. Headless performance is not identical to foreground Chrome or iPhone; analyze separately. No automatic competitive or deep referee runs. Manual browser remains available for real-device work.
