# Tournament startup and cancellation correction

The 2026-11-30 interrupted run never reached gameplay; the full-book parser
was still iterating positions. Replace it in E018 with deterministic random
byte-offset sampling, selecting the next full line, validating only sampled
positions, excluding canonical prior roots and duplicates. Max 2000 attempts,
20-second cooperative selection deadline; no full-book chess parsing.
This samples by preceding line length, not uniform unique board probability.
The book SHA is still checked/recorded by streaming bytes. Retain existing
frozen plan if present. This is a new selection method only for uncreated plans.

Live console.log, status.json, per-game live JSONL from first move, scoreboard
after every completed game. Q/Ctrl+C requests cooperative cancellation, and
five-minute batch admission stop includes setup. Active UCI searches have a
15-second watchdog; process startup/configuration uses 10-second command
timeouts. These are not an OS-level hard wall deadline (filesystem, process
cleanup, archive generation and active commands may add time). Incomplete games
are not scored or resumed with altered warm state; completed game JSON remains
atomic and resumable. No changes to C++ policies, node budget, schedule, engine
hashes or game outcome rules.

Standalone sampler tests: 200,000-line synthetic CRLF source, deterministic
selection, exclusion/duplicate handling, cancellation and bounded exhaustion.
Full Windows UCI execution remains unverified in assistant environment.
