# E025-B browser pilot (research only)

No production changes. The existing adapter wraps a **singleton** WASM engine, so do not construct concurrent wrappers or restart a failed session without reloading. This uses one serialized handle and complete startpos history. Explicit game/context identifiers and exactly two additional plies define same-side continuation; undo, divergence, same-position repeat and changed context reset conservatively. Call invalidate on external lifecycle changes; an in-flight search drains its bestmove but rejects the stale result. Worker error/timeout permanently poisons this session. This is a strict replay policy, not the eventual app API. The caller owns game/puzzle/configuration identifiers and legal game history; the research session validates UCI syntax, not chess legality.

From repository root, after pulling the research branch:

    node --test research/engine/experiments/E025/browser/session.test.mjs
    node research/engine/experiments/E025/browser/serve.mjs

Open http://127.0.0.1:8852 on the same computer. Use existing app engine assets (if missing, use the repository's documented fetch-engine setup). Do not run another engine or benchmark simultaneously. Select the original local research/engine/results/e025-referee-positions.jsonl. Run once, keep tab foreground, export e025-browser-pilot.jsonl. Reload after any error, and export partial logs. Server binds to loopback only; iPhone tests need a separate secure, isolated hosting plan and are not authorized by this pilot.

20 fresh fixed-node checks (10 pairs), then 180 timed searches (10 games x 6 decisions x 3 conditions). Conditions run serially in rotated game blocks, each block starts fresh; all receive the recorded human histories, not the predicted moves. Cold and warm fixed search request 200ms; adaptive uses the shared host deadline (default 220ms) minus elapsed preparation/queue time and 5ms reserve, capped at 2000ms. 220ms is a provisional cold-latency envelope, not a hard deadline; all three are measured against it. No extra search if remaining budget is below 50ms. No runtime guarantee: worker scheduling can overrun. Startup/configuration is excluded from the experiment; first decision in each block includes reset. Archive raw UCI reports and host timings, including any tab visibility transitions; skip comparisons for non-ok results and report them explicitly. Fixed-node gates test reset consistency, not efficacy of warm-state retention.

Native and WASM use different NNUE networks; do not compare score or speed directly. This is a development pilot on already-inspected games, not evidence of strength or mobile performance. Before advancement, repeat with rotated order across independent runs, verify actual browser asset hashes, use a fresh holdout and compare move quality at a common external referee. No automatic referee runs. Adaptive budget is a prototype, not a deployment policy.

Local Node tests and browser execution required before claiming validation.
