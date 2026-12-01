# E025 — Warm search memory, native pilot

Status: implementation prepared on the research branch; no engine experiment or production change authorized by this commit. Magnitude remains 384/384/0. The baseline and candidate must be the archived release binaries, not diagnostic builds. This is a native proxy, not evidence of WASM/mobile strength.

## Design

Use the existing TWIC 20-game corpus as a development pilot only. It has already been inspected. Deterministically select the first five eligible game IDs for each side to move; one game per provenance digest. Reconstruct six consecutive decisions for the same side, ending at each selected archived position (histories extend by exactly two recorded plies). All four conditions receive identical actual human-game histories, even when the recommended move differs. The first reply is a fresh-state control; later replies can reuse relevant search state. This is off-policy replay, not self-play or an Elo test.

- A-cold and F-cold: fresh UCI game token every reply.
- A-warm and F-warm: same token across the six replies of a game; new token for the next game.
- Four independent native processes; serial searches, cyclic order by game and reply. One thread, 32 MiB Hash, full verified NNUE, unrestricted strength, MultiPV 1, no pondering or tablebases.
- Before timed work, compare cold/warm processes of each variant at 100K nodes on the first reply of every selected game. Fresh tokens for both. Require identical bestmove, scores/bounds, nodes, depth, PV and scored trajectories after removing timing and NPS. Abort on divergence; no timed equality requirement.
- Then run 10 games x 6 replies x 4 conditions at 200 ms = 240 timed searches plus 40 fixed-node gates. Default cap 280 searches; no automatic deeper referee or tournaments. Plan-only opens no engine processes.
- All timed conditions start fresh after gating. No app changes, no new C++ code, no change to the upstream submodule or frozen binaries.

## Analysis and advancement

Save actual host elapsed time, engine counters, final bestmove and complete scored UCI trajectories. Report median/p95 elapsed time, count over nominal budget and budget + 20 ms, and median nodes. Native engine-call elapsed time is not browser end-to-end latency; startup/configuration excluded, per-search UCI preparation included.

Export exact full-history reply corpus and list of distinct candidates only where conditions disagree. Grade consequential comparisons with F004 depth 30 (50M node cap, 512 MiB, one thread); reuse archives, do not automatically grade every disagreement. Keep referee identity/configuration consistent. The analyzer records D26/28/30 gaps, marks at least 25 cp advantage at all three checkpoints as a directional improvement, keeps small differences and uncertain cases separate, and records qualified target-depth CP even if direction is unstable. Thresholds are provisional. Same move is a tie by identity. No extrapolation from ungraded moves. Compare A-warm/A-cold, F-warm/F-cold, F-cold/A-cold and F-warm/A-warm. Report the difference-in-differences in qualified target CP when both warm/cold deltas are available. Aggregate by reply and game, not event-level significance. No claim of Elo or causal mechanism from this screen.

If results justify continuing, confirm on new games, test real browser/device state lifetime and failure paths (new game, undo/divergent history, puzzles, options or worker changes), and run competitive validation separately. Standard tournaments already retain state across moves. Do not modify the app until explicit approval.
