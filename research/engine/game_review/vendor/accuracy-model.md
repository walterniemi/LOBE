# Accuracy model

How the accuracy percentage in the game review is computed, why each choice was made, and where it is
still weak. Implemented in `static/game.js` (`winPercent`, `moveAccuracy`, `gameAccuracy`, used by
`renderStatistics`).

## The formulas

**1. Evaluation → win probability.** Centipawns are not linear in "how won you are"; +900 and +1500 are
both winning. Accuracy has to be measured in win probability, not material.

```
winPercent(cp) = 50 + 50 * ( 2 / (1 + exp(-0.00368208 * clamp(cp, -2000, 2000))) - 1 )
```

**2. Per-move accuracy**, from the win percentage the mover *lost* on that move:

```
lost      = max(0, winPercent(before) - winPercent(after))      // both from the MOVER's side
moveAcc   = clamp(103.1668 * exp(-0.04354 * lost) - 3.1669, 0, 100)
```

A move that improves the position scores 100 — you cannot be better than perfect.

**3. Game accuracy**, a volatility-weighted mean of the per-move accuracies:

```
window  = clamp(ceil(nPlies / 10), 2, 8)
weight  = clamp( stdev(whitePOV winPercent over ±window plies), 0.5, 12 )
accuracy = Σ(moveAcc × weight) / Σ(weight)          // over that player's moves only
```

## Sign convention (easy to get wrong)

`eval_cp` from the analysis cache is **side-to-move POV**. So for move `i`:

- `evalBeforeCp` is already the **mover's** view.
- `evalAfterCp` is the **opponent's** view and must be negated.

This is the same reason `move_classifier.js` computes `cpl = evalBefore + evalAfter` (a sum, not a
difference). The white-POV series used for volatility flips on the opposite parity:
`whiteAfter = (i even) ? -evalAfterCp : evalAfterCp`.

## What was wrong before (fixed 2026-09-02)

The old code fed **average centipawn loss** into the exponent, which expects **win-percentage points**:

```js
whiteAcc = 103.1668 * Math.exp(-0.04354 * whiteAvgCplNum) - 3.1669   // WRONG input
```

Measured against real graded games:

| game | old | new |
|---|---|---|
| Caruana–So (2792 / 2765, avg CPL 4.8) | **80.7%** | **97.5%** |
| Keymer–So (2767 / 2765) | **58.1%** | **94.7%** |
| Nikolovski–Georgiev (one collapse) | **0.0%** | **75.9%** |

It reported 80% for a world-elite game and 0% for a 2520 GM who blundered once.

## Why these choices

- **Win% rather than CPL.** In a won position a "loss" of 300cp costs almost no win probability, so it
  is correctly barely punished. This is the main reason the numbers now agree with other sites.
- **Volatility weighting rather than a plain mean.** A plain mean is too forgiving on long games: 60
  accurate moves plus one catastrophe still reads ~98%. Weighting by positional volatility means a
  blunder in a sharp position counts more than drift in a dead one. Elite games barely move
  (98.1 → 97.5); games with a collapse drop properly (81.5 → 75.9).
- **No harmonic-mean term**, which Lichess blends in. A harmonic mean is dominated by its minimum: a
  single 0% move dragged Eren–Akgul to **0.5%**, which would be as misleading as the bug being fixed.
  A *floored* harmonic blend avoids that collapse, and was measured across all 212 games before being
  rejected: it moves every band by under a point and does not improve rating separation (see
  Calibration). The cost of omitting it is that we are slightly more generous than Lichess on a game
  containing one disaster.
- **Mate = ±10000cp** (`parseAndNormalizeScore`), clamped to ±2000 → ~99.9% win. Verified sensible:
  mate-in-3 → mate-in-1 costs nothing, while throwing a mate away (+10000 → +500) costs ~15 win points
  ≈ 50% for that move.

## Calibration (measured 2026-09-02, 212 graded games)

The weaknesses below were **measured, not argued**, against every graded game in
`lobbychess_sep1_PAPER.html` and `pages/sunday_column.html` that carries both players' ratings —
212 games, 423 player-sides. Reproduce with:

```
python scripts/grading/calibrate_accuracy.py
```

It needs no engine and no browser: the papers already carry `wcp` per ply, which is exactly the input
the formulas take. Re-run it after any change to the constants in `static/game.js`.

The first cut looked alarming. Bucketed by average Elo, the curve is nearly flat:

| elo band | n | accuracy | published norm (classical) |
|---|---|---|---|
| 2000–2200 | 50 | 88.9% | ~80–87 |
| 2200–2400 | 103 | 88.3% | ~85–90 |
| 2400–2600 | 100 | 88.5% | ~88–93 |
| 2600+ | 168 | 90.9% | ~93–97 |

Two points of separation across 800 Elo, where it should be closer to thirteen. But the corpus is
mostly **online blitz** (Titled Tuesday, 3+0), and those norms are for classical. Splitting on time
control resolves it:

| elo band | fast (blitz/online) | slow (OTB/classical) |
|---|---|---|
| 2000–2200 | 86.7% (n=26) | 91.2% (n=24) |
| 2200–2400 | 87.9% (n=67) | 89.0% (n=36) |
| 2400–2600 | 88.3% (n=92) | 91.4% (n=8) |
| **2600+** | 90.0% (n=136) | **95.0% (n=32)** |

Elite classical games land at **95.0%**, squarely inside the published range, and fast games sit 3–5
points below slow ones at the same rating — which is both expected and what other sites report. **The
model is not mis-calibrated**; the flat curve was time control plus selection bias (these are games
chosen for brilliancies, blunders and miniatures, not a random sample). No constants were changed.

The lower bands still read high (2000–2200 OTB at 91.2%), but that is the selection bias talking and
this corpus cannot separate the two. A real low-band calibration needs a *random* sample of club games,
which the paper does not collect.

## Known weaknesses

1. **Constants are inherited.** `0.00368208`, `103.1668`, `0.04354`, `3.1669` come from Lichess's fit
   to *their* data; the volatility window and clamps are ours. The measurement above validates the top
   of the range but not the bottom. **Do not tune these against the paper corpus** — it is selected,
   and tuning to it would fit the selection, not the model.
2. **Not comparable across time controls.** A 90% blitz game and a 90% classical game are not the same
   performance. Any accuracy shown next to a rating should carry the time control with it.
3. **Depth dependence.** Accuracy is only as stable as the analysis behind it; a shallow or cached
   analysis will not agree with a deep one. This matters more now that grading is otherwise
   reproducible (single-threaded, fixed depth).
4. ~~**Short games are noisy.**~~ **Fixed 2026-09-02.** Accuracy is suppressed to `—` below
   `ACC_MIN_MOVES = 10` of a player's own moves. Measured impact: 3 of 212 games.
5. ~~**Book moves inflate accuracy.**~~ **Measured, not worth fixing.** Excluding the first 10 plies
   moves the result by **~0.3 points** in every band (88.9 → 88.6, 90.9 → 90.6). Other sites include
   book moves too, so excluding them would cost comparability to buy nothing.
6. ~~**No harmonic term.**~~ **Measured, rejected.** A floored-harmonic blend (per-move floor 10%,
   averaged with the weighted mean) moves results **under 1 point** and does not improve separation at
   all (2000–2200: 88.9 → 87.9; 2600+: 90.9 → **91.0**, the wrong direction). It adds a second
   combination rule and a magic floor constant for no measurable gain.

## Verification

The formulas can be exercised straight out of the live file without a browser — slice from
`function winPercent(cp)` to `// Render statistics`, `eval` it, and feed it a `wcp` series from any
graded paper. That is how the numbers in the tables above were produced, and how the port from the
offline prototype was confirmed faithful (`caruana_so 97.5 / 97.3`, `nikolovski 79.3 / 75.9`).
