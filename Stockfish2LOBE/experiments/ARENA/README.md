# ARENA — competitive testing of the frozen candidates

**Prepared and functionally tested:**
- Smoke match, kill/resume test, and an independent result check against fastchess.

**No confirmation games have been played.** Starting the queue is the owner's decision.

## What runs

Every candidate plays an SPRT match against pristine **S000** at **100K nodes per move**, under one frozen spec (`arena-spec-v1.json`, sha256 `e2ecbfff…`).

| Order | Candidate | Source | Question |
|---|---|---|---|
| 1 | **DISSENT-G1** (CONF-A) | `frozen-confirmation-v1` | Is the original DISSENT stronger than Stockfish? |
| 2 | DISSENT-G3P | RD-002 build v1 (all gates passed) | Pure-dose DISSENT |
| 3 | DISSENT-G3X | RD-002 build v1 | DISSENT with pruning-stage relief |
| 4 | DEFER-G2I | RD-002 build v1 | Ordering-isolated DEFER |
| 5 | ANCHOR-G2P | RD-002 build v1 | Pure-dose ANCHOR |

**Match conditions:**
- 25,000 fresh openings that LOBE has never used. Each opening is played twice, with colours reversed.
- 1 thread, 32 MB hash, a 150-move draw cap, no other adjudication.

**SPRT:**
- elo0 = 0, elo1 = 5 (logistic), α = 0.01, β = 0.05, pentanomial.
- The 0.01 is Bonferroni over the five candidates.
- Cap: 40,000 games. Hitting the cap means *inconclusive*.

**What the outcomes mean:**
- **H1 accepted:** the candidate is better by about 5 Elo or more at 100K nodes. It advances to equal-time and higher-budget tests (separate approval).
- **H0 accepted:** no meaningful gain. The candidate is archived as tested and not re-run.

**Screen rule (owner decision, 2026-12-04, made at 239 games of CONF-A).** Each match ends after its **first 700 opening pairs (1,400 games)**, or earlier if the SPRT decides; 720 was revised to 700 by the owner before any enhanced-engine game. Results use exactly those 700 pairs, which gives about **±10 Elo at 95%**; the per-pair spread measured in CONF-A is 137 Elo. Turn it off with `-MaxPairs 0`.

**Amended 2026-12-04, 13:53, by owner decision, before any final screen result** (RD-002 §10). Real Stockfish search gains are about +1 to +3 Elo, below what this screen can resolve, so the screen now only rules engines out:

| Result | Meaning | Next step |
|---|---|---|
| 95% upper bound < 0, or mechanical/activation failure | Clearly harmful or broken | Archive |
| Anything else (including lower bound > 0) | Not ruled out; observed gains are shrunk (prior SD 2 Elo) | Eligible for Stage 2: 500K–1M nodes, about 20,000 games, 2–4 finalists, cloud, separate approval |

*Superseded original:* lower bound > 0 led to equal-time confirmation; an interval containing 0 meant archive as screened; an upper bound < 0 meant archive.

The chance that the screen shows a gain is 2% when the true effect is 0, 16% at +5 Elo, 50% at +10, 84% at +15 and 98% at +20. The screen answers the diminishing-returns question: *is any candidate worth roughly 15 Elo or more?* With five candidates, about a 12% chance that one passes by luck alone is why passers must be confirmed.

## Commands (PowerShell)

```powershell
cd C:\Users\walte\chessprogram\LOBE\Stockfish2LOBE\experiments\ARENA

# Everything, in order (skips finished candidates, resumes an interrupted one):
.\Run-Queue.ps1 -Workers 12

# Or one candidate at a time:
.\Run-Arena.ps1 -Candidate DISSENT-G1 -Workers 12

# The four enhanced engines at once, 12 workers in total (3 each), one scoreboard refreshing every 10 games:
.\Run-Parallel.ps1 -Workers 12

# A match started before the screen existed (e.g. CONF-A): in a second window, stop it at 700 pairs:
.\Stop-AtPairs.ps1 -Candidate DISSENT-G1
#   ...then run Run-Queue.ps1 again: DISSENT-G1 is finalized from its first 700 pairs and the queue continues.

# Pause: Ctrl+C. Resume: run the same command again.
# Leaderboard at any time:
py -3 -I -B report.py --arena C:\Users\walte\chessprogram\LOBE-Arena --spec arena-spec-v1.json
```

**Detailed scoreboard.** `Run-Arena.ps1` and `Run-Parallel.ps1` open it in its own window. It refreshes **every 10 finished games** across all running matches and counts only each match's first 700 openings, as the result does. `-NoScoreboard` disables it on `Run-Arena.ps1`. The PGN records nodes, seldepth, nps, hash use and clock. To run it by hand:

```powershell
py -3 -I -B scoreboard.py --every-games 10 --until-idle --max-pairs 700
```

It reports W/D/L overall and by colour, Elo, LOS, LLR, pentanomial, kNPS, depth and seldepth (overall and by game phase), hash use, lowest clock, pace, time to the cap, and how games ended. It writes `LOBE-Arena\arena-v1\scoreboard.md`.

**Workers.** Raise `-Workers` up to about 20 on this 24-core machine if nothing else is running. At fixed nodes the worker count changes only speed, never results.

**Outputs.** Each match writes to `LOBE-Arena\arena-v1\<Candidate>\`:

| File | Contents |
|---|---|
| `games.pgn` | All games |
| `fastchess.out` | Live output |
| `summary.json` | Independent recomputation |
| `DONE` | Present when the match is finished |

The leaderboard is written to `LOBE-Arena\arena-v1\leaderboard.md`.

**Safeguards (automatic):**
- Binaries, network and openings are SHA-256-verified before and after every session.
- A `RUNNING` lock prevents two sessions on one match.
- fastchess state is saved after every game.
- Identical replays after a resume are detected and dropped; a non-identical duplicate stops the summary.

## Expected duration

Measured speed is about 0.24 s per engine move (about 424K nodes/s per engine with 4 concurrent games), or about 30–45 s of worker time per game. At 12 workers that is roughly **1,000–1,300 games per hour**.

| True effect | Expected games | Time at 12 workers |
|---|---|---|
| None | ~7,800 | ~6–8 h |
| +5 Elo | ~11,900 | ~9–12 h |
| Worst case (+2.5 Elo) | ~17,800 | ~14–18 h |

All five candidates take roughly **2–3.5 days at 12 workers**, or about 40% less at 20 workers. A strongly better or worse candidate stops much sooner.

## Essential versus optional

| Essential (in this order) | Status |
|---|---|
| RD-002 build v1: 29 builds, 40 identity gates | **Done.** All passed. |
| Freeze the 4 enhanced competitive binaries | **Done** (`LOBE-Arena\frozen-rd002-v1`, hashes in the spec) |
| Fresh openings, frozen spec, runner, resume, independent check | **Done**, smoke- and resume-tested |
| CONF-A (DISSENT-G1) | Ready. Needs the owner's go. |
| 4 enhanced candidates | Ready (queue items 2–5) |
| Equal-time (10+0.1, P-cores) and 400K/1M tests for SPRT passers only | After results; separate approval |

**Deferred until a specific question needs them:**
- RD-002 G1–G3 diagnostics on D2.
- The R1/R1.1 amendments (build v2 instrumentation, placebo calibration, policy dose-response, the DEFER cohort).
- CIA-002.

These are documented, not implemented. The diagnostic binaries already built (DIAG, ADMIT, PLACEBO, PARENT twins in `LOBE-Arena\rd002-build-v1`) are kept for when a result needs explaining.
