# LobbyChess Move Classifier: How It Grades Moves

**Audience:** anyone presenting the feature, plus us and our assistants tuning it.
**Source of truth:** [`static/js/move_classifier.js`](../static/js/move_classifier.js). Every number in this document comes straight from that file. If you change a threshold, change it there and update this doc.
**Fixtures:** [`static/js/move_classifier.test.js`](../static/js/move_classifier.test.js) (run `node static/js/move_classifier.test.js`).

---

## 1. The one-paragraph version

When you finish a move, the classifier gives it two independent labels. First, a **grade** for how much the move cost you objectively (Best, Excellent, Good, Inaccuracy, Mistake, Blunder). Second, an optional **annotation** for something special about it (a Great find, or a Miss). A move can be both, for example objectively "Best" and also annotated "Great." The grade answers "how accurate was this," the annotation answers "was there a story here." We keep them separate so the annotations never distort the accuracy stats.

There is exactly one **per-move** classifier (`classify`, "Stage 1"), and it runs on both the live game page and the post-game review page. Given the same input evidence it returns the same result, so the single-move logic never diverges between the two surfaces. Two things can still make the review page show a different badge than live: the underlying engine evaluations differ (live and post-game use different evaluation sources and time budgets, Section 7), or the review page runs a **Stage 2 game-level pass** (`reconcileGame`) that the live path deliberately does not (Section 8). Stage 2 can demote a badge once the whole game is visible, which is a considered verdict, not a disagreement.

---

## 2. The vocabulary you need first

### Centipawn (cp)
Chess engines score a position in **centipawns**. 100 cp equals roughly one pawn of advantage. A positive score favors the side to move. A forced checkmate is reported separately and, when it enters our math, is treated as **±10000 cp** (a huge number that dwarfs any normal material count).

### Evaluation before and after (POV)
For every move we look at two engine evaluations:

- **evalBefore**: the score of the position before the move, from the **mover's** point of view.
- **evalAfter**: the score of the position after the move, from the **opponent's** point of view (because it is now their turn).

To get the mover's score after the move we just flip the sign: `humanAfter = -evalAfter`.

### Centipawn loss (CPL): our core accuracy measure
CPL is how much the move cost the player. It is a **signed** value:

```
CPL = evalBefore + evalAfter          (clamped to the range -500 .. +500)
```

That formula looks odd until you remember the POV flip. In the mover's own point of view the loss is `evalBefore - humanAfter = evalBefore - (-evalAfter) = evalBefore + evalAfter`.

- A large positive CPL means the position got much worse for the mover. Bad.
- A CPL near zero means the move held the evaluation. Good.
- CPL can be **negative**. That happens when the played move scored better than the engine's cached top line, usually because two fast evaluations disagree slightly. We keep the sign rather than hide it, because it carries information: a non-top move with a negative delta is genuinely Excellent, not suspicious.
- We clamp to ±500 so a single mate-score swing cannot produce absurd numbers.

One place treats CPL differently. The **accuracy percentage** in the stats panel floors each move at zero (`max(0, CPL)`), because you cannot average in "negative loss." The grade ladder itself uses the signed value.

**CPL is the input to the grade ladder in Section 3.**

### Standing: where you actually stand after the move
Separate from how good the move was, we report where the game now sits, from the player's point of view, using `humanAfter`:

| Standing | Player score after move (cp) | Sentence shown |
|---|---|---|
| mating | ≥ 9000 | "You have a forced mate." |
| winning | ≥ 250 | "You're winning." |
| better | ≥ 80 | "You hold the edge." |
| level | between -80 and +80 | "The position is about level." |
| worse | -80 to -250 | "You're slightly worse." |
| losing | -250 to -9000 | "You're losing." |
| mated | ≤ -9000 | "You're getting mated." |

This is why the commentary never says "you're in control" while you are behind: the standing is computed from the real evaluation, not assumed from the grade.

---

## 3. The objective grade (the accuracy ladder)

Every move gets exactly one grade. The classifier checks these rules **in order** and stops at the first match.

| Order | Condition | Grade |
|---|---|---|
| 1 | You allowed a forced mate that was not already coming (see "Mate override") | **Blunder** |
| 2 | You played the engine's number-one move | **Best** |
| 3 | CPL ≤ 25 | **Excellent** |
| 4 | CPL ≤ 40 | **Good** |
| 5 | CPL ≤ 80 | **Inaccuracy** |
| 6 | CPL ≤ 250 | **Mistake** |
| 7 | CPL > 250 | **Blunder** |

So the plain-English bands are:

- **Best**: matched the engine's top choice.
- **Excellent**: within 25 cp of best.
- **Good**: within 40 cp.
- **Inaccuracy**: 40 to 80 cp lost.
- **Mistake**: 80 to 250 cp lost.
- **Blunder**: more than 250 cp lost, or allowed forced mate.

### Two honesty adjustments to the ladder

**Winning-side dampening ("you were already crushing").**
If you were already winning decisively and you stay winning decisively, a clumsy-but-still-winning move should not be branded a mistake. When `winningHeld` is true, rules 5, 6, and 7 all collapse to **Good** instead of Inaccuracy / Mistake / Blunder.

```
winningHeld = evalBefore >= 600  AND  humanAfter >= 400
```

(You were at least +6 pawns before, and you are still at least +4 pawns after.)

**Losing-side honesty ("it was already lost, but do not pretend it was fine").**
This is the mirror guard, and it is deliberately weaker. When `losingHeld` is true, a move that would grade Blunder is softened only to **Mistake**, never to Good. A worsening move in a lost position is still an error, just not a dramatic one.

```
losingHeld = evalBefore <= -600  AND  humanAfter <= -400
```

The asymmetry is intentional: we forgive slow wins, we do not whitewash a collapse.

### Mate override
Mate dominates centipawns. If, after your move, the opponent has a forced mate, and you were **not** already being mated, the move is a **Blunder** ("you allowed forced mate"), regardless of CPL. Mate scores are detected from the engine's `mate N` string, not from the ±10000 clamp.

---

## 4. The annotations (the "story" labels)

Annotations sit on top of the grade. They are stored in a separate field (`special`) so they never overwrite the objective grade. There are four: **Miss**, **Great**, **Brilliant**, and **Legendary**. Miss and Great are covered in depth below; the two prestige tiers (Brilliant and Legendary, live since 2026-07-19) are summarized after Great, with the full model in `brilliant-move-spec.md` and the live-versus-candidate picture in `move-grading.md`.

### Miss: you were handed a chance and let it slip
A Miss is not just a bad move. It specifically means the opponent gave you something and you gave it back. All of these must be true:

- You did **not** play the engine's top move.
- You were **not** already winning-held.
- The opponent actually handed you something: `opponentGift = evalBefore + prevEvalCp` is at least **100 cp**. (`prevEvalCp` is the evaluation two plies back, before the opponent's last move, so this measures how much their move worsened their own position.)
- The move cost real value: **CPL ≥ 80**.
- You had a genuine edge to squander: **evalBefore ≥ 80**. (This blocks calling it a Miss when you were already losing, for example when the opponent goes from +8 to +6.)
- Your standing dropped a class: winning to equal, or equal to losing, measured with ±150 cp bands.

There are also two shortcuts that do not need a prior gift, because the resource lost is unmistakable:

- **`missed_forced_mate`**: you **had a forced mate available and threw it away**. This is a Miss even when the move leaves you overwhelmingly winning (it runs before the winning-held gate, so dropping a mate while still up a queen still counts).
- **`missed_draw`**: the position was a **unique draw** (the only move held, see the draw-resource model below and in Section 5) and you played it into a loss. This is the losing-side mirror of the squandered gift: there was no prior edge to squander, only the draw itself.

Note: the ±150 cp result-class bands used here are intentionally simpler than the standing bands in Section 2. They exist only to detect whether an opportunity class was lost (winning, equal, or losing), not to render the player-facing standing sentence.

A Miss keeps its underlying grade, and it is shown as a **two-layer verdict** so the grade stays visible: "Blunder. Missed Draw." rather than a bare `✗`. The three Miss reasons in use are `squandered_gift` (shown as "Missed Opportunity", a handed advantage given back, which does **not** claim a win existed), `missed_draw` ("Missed Draw"), and `missed_forced_mate` ("Missed Mate"). The reason is carried in `specialReason` (Section 11).

### Great: the uniquely strong, non-obvious move
This is the label people ask about most, so Sections 5 and 6 are devoted to it. In short, a Great move is the engine's top move, **clearly stronger than every alternative**, and **not one of the obvious moves that anyone would find**.

There are two flavors, both carried in `specialReason`: **`engine_gap`**, the general uniquely-best move (a large gap to the second-best, Section 5), and **`unique_draw_resource`**, the only move that **holds a draw**. The draw-resource flavor comes from a `drawResource` signal computed once per move: a position that is roughly level (`|evalBefore| ≤ 20 cp`) is `unique` when the runner-up clearly loses, `non_unique` when several moves hold, or `unknown` when the data is absent or mate-valued (fail closed). Only a `unique` draw earns Great, and only after the same obviousness gates. This replaced the old brittle "dead draw" veto that keyed on the eval rounding to exactly 0.00 (and so flapped on search noise and buried genuine defensive holds like Reti's `Kg7`).

### Brilliant and Legendary: the prestige tiers
Brilliant (`!!`) and Legendary (`★`) sit above Great, and shipped on 2026-07-19. Both run behind the same obviousness gates as Great (a Brilliant can never be a recapture, a free grab, an attacked-piece save, a near-forced move, or a dead-draw shuffle) and both must clear the losing-side prestige floor (Section 6). The one difference from Great: the "already winning" cleanup gate is **waived**, because a real sacrifice or forced mate is brilliant even from a winning position.

**Brilliant** fires on either of two triggers:

- **Mate initiation.** The move creates a forced mate that did not already exist. If the position was already a forced mate, this move only walks it forward, and the credit belongs to the move that *created* the mate, not the ones that execute it. A created mate-in-1 is too obvious to count on its own.
- **Sacrifice.** The move leaves a minor piece or better legally capturable for a **net** material loss, and the move is near-best. "Net" is the point: an even trade, where you take a knight and the opponent takes yours back, is not a sacrifice. We do not reason about whether the opponent should accept; a strong engine still rating the move near the top is the whole soundness test. This is a **lite one-level exchange** check, so it can miss deep multi-capture combinations, the accepted v1 tradeoff.

**Legendary** fires on **pawn defiance**: a bishop-or-higher piece moves, without capturing, to a square attacked by two or more enemy pawns, at least one of which can legally take it, and the move is near the top of the engine's list. It is the "fans throw gold coins" pattern, a queen parked between two pawns as the best move on the board. Legendary is deliberately a *shape* detector, unlike Brilliant, because it is the spectacle tier and spectacle is partly aesthetic; the near-top gate is what keeps a blunder from ever wearing the crown.

**Known limit.** A deeply hidden move (the famous `Qg3`, buried until depth 20) does not read as near-best at the production first pass, so it is not badged yet. That needs the Hidden trigger, which is specified but not built. See `move-grading.md` for the live-versus-candidate map.

---

## 5. What "uniqueness" means

"Uniqueness" is measured by the **gap** between the best move and the second-best move, both scored from the mover's point of view before the move:

```
uniquenessGap = evalBefore - secondBestCp
```

We require the gap to be at least **80 cp** for a move to even be considered Great. A big gap means "every other move is clearly worse," in other words this position has essentially one right answer.

**Where the second-best score comes from:** the engine returns more than one line. Live commentary uses the coach evaluation, which already computes the top **3** lines (`multi_pv = 3`) at no extra cost. Post-game review asks the engine for the top **2** lines (`multiPv = 2`) at depth 15. The second line's score is `secondBestCp`. If for any reason there is no second line, Great is refused (fail-closed). Because the gap is the fragile part, a provisional Great is then re-checked at greater depth (see "Verifying Great" in Section 6).

**The crucial subtlety, stated plainly:**

> A uniqueness gap proves **criticality** (there is only one right answer). It does **not** prove **difficulty** (that the answer was hard to find).

Some "only moves" are obvious. If your knight is attacked and one square saves it, that move is unique (big gap) but trivial to find. Uniqueness alone would over-award those. That is exactly what the guardrails in Section 6 exist to filter out.

---

## 6. Guardrails: why they exist and what each one does

The guardrails are the difference between our classifier and the naive "big gap equals brilliant" mistake that many tools make. **A move is only Great if it is critical AND survives every guardrail.**

Two families of guardrail exist.

### Eligibility gates (a move must pass all of these to be considered)

| Requirement | Value | Why |
|---|---|---|
| Played the top move | must match | A "great" move that is not even best makes no sense. This already implies the move lost nothing, so there is deliberately **no separate CPL gate** on Great: once you are on the engine's #1 move, a measured CPL above zero is just eval-noise (the before-ply and after-ply searches disagreeing on the same move, common in sharp or won-endgame positions) and must not block a genuine find. |
| More than one legal move | legal count > 1 | If there is only one legal move, it is Forced, not Great. |
| Not near-forced | NOT (legal count < 4 AND the king has no legal move) | With fewer than four legal moves and a boxed-in king, a large gap only means the alternatives are bad, so the best move is obvious, not a find (the real case: `Be7` blocking `Rxe5+` when the only other move, `Qe7`, hangs the queen). A king that *can* move is exempt, since choosing the one safe or winning king square is a genuine find. |
| Not a dead draw | evalBefore is not a flat 0.00 | The engine reports exactly 0 cp only for a theoretical dead draw (a fortress). Holding a draw is correct play, not a find, so a fortress must not rain Greats (a real game handed out five Greats for shuffling a bishop in a drawn king-and-pawn ending). Every genuine near-equal defensive Great sits slightly off zero (`Kf8` at -8 cp), so a flat 0.00 cleanly separates the dead draw. Great-specific: a Brilliant sacrifice that *forces* a draw from a worse position has a trigger and is judged separately. |
| Not "already winning" (cleanup) | **second-best** move's eval < 200cp | The honest test of "was this move decisive" is the *second-best* move, not the best. If even the second-best keeps you clearly winning (≥ 2 pawns), finding the very best move was cleanup, not a find. Keyed on 2nd-best so a precise only-move that turns a lost/equal position into a win (its 2nd-best is bad) still qualifies, e.g. `Nf6` forcing mate where every other move loses. An earlier version keyed on the best/position eval and wrongly suppressed those precise saves. Also handles mate scores naturally. |
| A real second-best exists | secondBestCp present | Without it we cannot measure uniqueness, so we refuse (fail-closed). |
| Uniqueness gap | ≥ 80 cp | The core "there is one right answer" test (Section 5). |

### Obviousness gates (any one of these cancels Great)

These are the heart of the doctrine. Each one describes an "obvious candidate that succeeds," a move so natural that finding it deserves no special credit. Each has a reason code we can log.

| Guardrail | Reason code | Plain English | Real example |
|---|---|---|---|
| Recapture | `great_suppressed_recapture` | You took back on the square the opponent just captured. Obvious. | any "he took, I took back" |
| Free-material grab | `great_suppressed_free_material` | You captured a piece or pawn the opponent cannot recapture. Taking a hanging thing is obvious. | `Bxa4` winning a loose pawn |
| Obvious piece save | `great_suppressed_obvious_save` | The piece you moved was itself under attack, and you quietly moved it to safety (king excluded). | `Ne4` saving an attacked knight, `Bd7` blocking a check with a hanging bishop |

There is deliberately **no in-check gate**. See the note below.

Plus three fail-closed safety refusals, which suppress Great whenever we cannot verify it: no position data (`great_suppressed_no_position`), no chess engine available (`great_suppressed_no_engine`), or an illegal move string (`great_suppressed_illegal_move`), and the missing second-best case (`great_suppressed_missing_second_best`).

### The two rules that make the free-material and save gates precise

**Free material, for v1, means "no recapture."** We do not blanket-ban captures, because captures can be brilliant. The test is: after the capture, can the opponent take back on that square? (A future version could use a fuller static-exchange evaluation to judge whether a recapturable capture still wins material, but v1 keeps it to the simple, cheap recapture check.)

- **No recapture** means you won free material. That is obvious. Suppress.
- **A recapture exists** means it was a trade or a release of tension, where the timing or the choice of which piece captures can genuinely be great. Leave it eligible.

This is what protects real cases like French-structure pawn tension, or two pieces that can both capture where only one is correct. Those capture into defended squares, so a recapture exists, so they stay eligible.

**The piece-save gate only fires on quiet, non-checking moves, and never on the king.** "Move the attacked piece" is only obvious when it is a simple retreat. If the attacked piece moves with force (it captures something, or gives check), that can be a real tactic, so we do not suppress it. The king is also excluded: a king's square counts as "attacked" whenever it is in check, but stepping the king to the one safe square is a find, not a material save.

**Why there is no in-check gate (and the `Bd7` vs `Kf1` distinction).** We used to cancel Great on any reply to a check. That was too blunt: it correctly killed obvious forced replies but also buried genuine finds, a king threading to the only safe square, or a quiet interposition by a piece that was not itself attacked. So we judge the **move**, not the position. Three in-check cases now separate cleanly:

- **`Bd7`** (Black in check from `Qc6`, and the bishop it moves is itself attacked down the c-file): the moved piece was en prise and the move is quiet, so the attacked-piece-save gate fires. **Best, not Great.** The gap was 365 (only `Bd7` held), so it was critical, but critical is not the same as hard: "block the check with your hanging bishop and hit the queen" is the first move anyone considers.
- **`Kf1`** (White king in check, one escape square holds a +5 win, the rest collapse to roughly equal): the king is excluded from the attacked-save gate and there is no in-check gate, so it stays **Great**.
- **A pure interposition by a piece that is not itself attacked**: no gate fires, so it is Great-eligible on its uniqueness gap alone.

### The lesson from the `Kf8` case (why we do NOT have a "defends a piece" gate)

In a real game, `17...Kf8` was flagged Great and it was correct to keep it. The bishop on e7 was hanging to the rook. There were seven obvious ways to move the bishop, and every one of them lost two pawns or more. The only move that held was a quiet king step that defends the bishop from a distance.

That is a genuine great defensive find. It teaches the boundary of the doctrine:

> Suppress Great only when the winning move is **itself** the obvious candidate (save the attacked piece, recapture, grab free material, answer a check). Keep Great when the obvious candidates fail and a non-obvious move is required.

The guardrails all test properties of the **move you played**. `Kf8` is not an attacked piece moving, not a recapture, not a capture, not a check response, so it passes. The obvious candidates (the bishop moves) are different moves that simply fail. We must **not** add a "this move defends a hanging piece" gate, because it would wrongly kill exactly these defensive finds.

### Verifying Great (the second pass)

**Retired on the site, 2026-11-02 (owner: spare the shared engine).** `/analysis` and the game-over popup award Great from the evaluations made during play, with no second pass. The evidence, measured with local Stockfish 19 on 7 first-pass Greats from 7 real games: all 7 stayed Great at depths 15, 18 and 20, and the smallest first-pass gap was 159 cp, about twice the 80 cp limit. The search during play, 0.2 seconds with two lines, already reached a median depth of 17 on that machine (range 15 to 29), so depth 20 was only a few plies deeper. Seven is a small sample and none sat near the limit, so a Great right at 80 cp can still be search noise; that is the accepted cost. The rest of this section describes the rule as it was. `verifyGreat` remains in `static/game.js` only inside the old in-page review, which nothing calls now.

Everything above runs on the first, fast grading pass at depth 15. Every other label tolerates that fine, but **Great is the exception**: it stands entirely on the uniqueness gap (best minus second-best), and the second-best line is the noisiest thing an engine reports at shallow depth. A borderline gap near the 80 cp threshold could wobble across it from search noise alone.

So a Great is treated as **provisional** until it survives a deeper look. When the first pass awards Great, we re-search that one position at a **fixed depth 20** (deterministic and reproducible, unlike a time budget) and keep the label only if both of these still hold:

- the played move is still the engine's top move, and
- the uniqueness gap is still at least 80 cp.

Only a verification that **runs and disagrees** downgrades the label: if either of those two conditions fails at depth 20, the Great is dropped and the move keeps its plain objective grade. If the deep check simply **cannot run** (a network error, a rate limit, an endpoint hiccup), we keep the first-pass Great, because it already passed the gap gate and a transient failure must not silently erase a confident Great. Greats are rare (often zero or one per game), so this adds at most a few extra searches to a whole-game review. Clear Greats pass instantly: in the calibration game, `Kf8` had a gap of 167 cp at depth 15 that grew to 214 cp at depth 20, so it survives comfortably. The second pass only matters for the borderline cases, which is exactly where shallow-depth noise would otherwise mislead us.

### Losing-side prestige floor

This is built and passing fixtures, and it applies to Great, Brilliant, and Legendary alike (all three are live). It is the mirror of the winning-side cleanup rule: we damp prestige at **both** ends of the evaluation, not just the top.

> **A prestige annotation (Great, Brilliant, or Legendary) is reserved for moves that leave the player at least roughly level. A uniquely best move that still leaves the player clearly worse keeps its objective grade, usually Best, but receives no `!` or `!!`.**

The rule uses `humanAfter` (the player's standing after their move, which `classify()` already computes):

- **Eligible** when `humanAfter >= PRESTIGE_MIN_AFTER_CP` (planned value **-80 cp**). So a move that holds equality, or leaves the player only slightly worse (down to about -0.80), can still be Great.
- **Suppressed** when `humanAfter < -80`, or when the opponent still has a forced mate after the move (an explicit check, not inferred from the numeric clamp). Delaying a mate is resistance, not a find.

**Why the mate-escape case needs no special handling.** The floor already covers it. If you escape a forced mate but land at -3.0, then `humanAfter` is -300, which is below the floor, so it is Best only. This is the deliberate ruling: escaping a forced mate into a still-losing position is excellent defense but not a prestige find. It matches chess.com, and it keeps `!` meaning "you found something exceptional **and** it worked."

**Wow-triggers do not override this.** A genuine sacrifice, hidden move, or mate waives the winning-side cleanup rule (a brilliancy can be brilliant even when already winning), but it does **not** waive the losing floor. Otherwise we would print the confusing "Brilliant, but you are losing."

**Scope.** The floor gates only the special annotation. It never touches the objective grade, CPL, accuracy statistics, winning/losing dampening, or Miss. Exact tablebase handling (saving a draw qualifies; merely prolonging a tablebase loss does not) is **deferred to the future server layer**, since the client has no tablebase.

**Guard case.** `Kf8` leaves Black at -8 cp (dead level), comfortably above the -80 floor, so this rule does **not** disturb our canonical defensive Great. Every winning-side Great is positive after the move and is likewise unaffected.

Planned reason codes: `great_suppressed_still_worse` (-80 to -250), `great_suppressed_still_losing` (below -250), `great_suppressed_still_mated` (forced mate remains), with `brilliant_` and `legendary_` variants later. The floor is applied **late** (after the existing obviousness and cleanup gates) so debug output can still show that the move would otherwise have qualified.

---

## 7. The engine settings behind the numbers

| Setting | Value | Where |
|---|---|---|
| Score unit | centipawns; mate treated as ±10000 | throughout |
| CPL clamp | -500 to +500 | classifier |
| Live evaluation source | coach `current_eval`, top 3 lines (`multi_pv = 3`) | reuses the coach eval, zero extra engine calls |
| Post-game engine call | fixed **depth 15**, top 2 lines (`multiPv = 2`) | `/api/stockfish/bestmove` |
| Great verification (2nd pass) | retired on the site 2026-11-02; was fixed **depth 20**, top 2 lines, only for provisional Great candidates | was `/api/stockfish/bestmove` |
| Accuracy percentage | Lichess sigmoid: `103.1668 * exp(-0.04354 * avgCPL) - 3.1669` | stats panel |

A note on depth. The post-game path runs at a **fixed depth 15**. (The engine endpoint reads a `depth` parameter and ignores any time budget, so a fixed depth is what actually runs, which is good: it is deterministic and reproducible, unlike a time budget that drifts with server load.) In one measurement against a real game, production's depth-15 evaluations sat within about **6 cp on average, 20 cp worst case**, of a depth-20 search. Our grade bands are 25 to 250 cp wide, so that is comfortably close enough for the base grades. It is still not a substitute for deep analysis, which is the job of the future server Evidence Engine (Section 8).

**The one exception was Great**, which rides on the uniqueness gap, the noisiest quantity at shallow depth. It had a second pass until 2026-11-02: see "Verifying Great" in Section 6.

---

## 8. What is shipped, and what is deliberately not

We run three layers, and we are honest about which one we are in.

**Layer 1, shipped: Live Commentary.** Grades your completed move after the bot replies, using the coach evaluation. Cheap, retrospective, no extra engine calls. Tells you *what happened*.

**Layer 2, shipped: Unified post-game review.** The same classifier on the review page, with the full grade plus the Miss, Great, Brilliant, and Legendary annotations, statistics, and an annotated PGN export. Tells you *what you missed*. This is also where **Stage 2 reconciliation** runs (`reconcileGame`, below): after every move is graded, a whole-game pass caps one anchor badge per forced-mate episode and suppresses repeated fortress-hold Greats. Live commentary (Layer 1) shows the **provisional** badge; the review page shows the **reconciled** one, and they diverge on purpose.

**Layer 3, deferred: the Evidence Engine.** A future server-side grader that would prove concrete refutations, replace the current lite sacrifice check with a full static-exchange validation, add the Hidden trigger, and drive an "Explain" mode. Tells you *why*. Not built yet, and on purpose.

Where the badges stand today:

- **Brilliant and Legendary are live** (since 2026-07-19), computed client-side. Brilliant uses a **lite one-level exchange** check for sacrifices rather than the full Evidence Engine validation, and deeply hidden brilliancies (the `Qg3` archetype) are not caught yet. The full live-versus-candidate picture is in `move-grading.md`.
- **The draw-resource Great and two-layer Miss are live** (since 2026-08-04): the unique drawing move earns Great, and Miss carries `missed_draw` / `missed_forced_mate` / `squandered_gift` reasons in a two-layer verdict.
- **Stage 2 `reconcileGame` is live in review** (since 2026-08-06): mate-episode anchoring and draw-repetition suppression, validated on a 124-position mate corpus.
- **All badges show during live play.** `SHOW_GREAT_LIVE`, `SHOW_BRILLIANT`, and `SHOW_LEGENDARY` are all `true`. They remain as one-line kill switches, so any class of false positive can be turned off fast if real games surface one (as they have: the near-forced, dead-draw, and even-trade fixes all came from live play).

### Stage 1 vs Stage 2 (why the split matters)
Everything in Sections 1 through 7 is **Stage 1**: `classify()` scoring one position with no view of the future, which is what makes it safe to run live. **Stage 2** is `reconcileGame()`, a post-game pass that needs the whole game. It exists because two kinds of over-badging are invisible to a single-position view: a forced-mate attack where every routine follow-up check looks like a unique "only move" Great, and a fortress where each shuffle move is locally the unique hold. Stage 2 walks the game, tracks who owns the forced mate after every ply to group each attack into one **episode**, keeps a single anchor badge (the sacrifice or the move that created the mate), and demotes the rest to their plain grade; it likewise demotes a **repeated** unique-draw Great by the same side. It only demotes, never changes the objective grade, and never removes a Miss. Full model and build order in `move-grading-roadmap.md`; reproduction tools (`mate_episode_probe.py`, `mate_corpus_report.py`) in `scripts/grading/`.

---

## 9. The statistics model (why annotations do not corrupt accuracy)

There are two independent tallies:

- **Accuracy distribution** counts the objective **grade** (Best, Excellent, Good, Inaccuracy, Mistake, Blunder). A move that is Best-and-Great still counts as Best here.
- **Highlights** count the **annotations** (Great, Miss) separately.

The per-move visual uses `displayGrade = special || grade` (so a Great move shows its Great badge), but that is a display choice only. It never feeds the accuracy math. This is the single most important rule of the stats model: the annotation changes what the badge looks like, not what the accuracy count says.

---

## 10. Symbols and colors

| Label | Symbol | Color |
|---|---|---|
| Best | (none) | green `#2e7d32` |
| Excellent | (none) | green `#43a047` |
| Good | ✓ | `#7cb342` |
| Inaccuracy | ?! | amber `#f9a825` |
| Mistake | ? | orange `#ef6c00` |
| Blunder | ?? | red `#c62828` |
| Great | ! | teal `#00838f` |
| Brilliant | !! | cyan `#1abc9c` |
| Legendary | ★ | gold `#d4af37` |
| Miss | ✗ | deep orange `#e65100` |

Best and Excellent show no symbol on purpose, so the move list stays clean and only flags the moments that matter. When more than one special badge could apply, the highest tier wins: Legendary over Brilliant over Great.

---

## 11. Reason codes (for debugging and tuning)

The classifier records *why* it decided what it did.

**`specialReason`** (the canonical reason for whichever badge survived, display-only, never tallied): Great is `unique_draw_resource` or `engine_gap`; Brilliant is `sacrifice` or `mate_initiation`; Legendary is `pawn_defiance`; Miss is `missed_draw`, `missed_forced_mate`, or `squandered_gift`. `formatMoveVerdict()` turns this into the two-layer label ("Blunder. Missed Draw.") shared by live commentary, the review tooltip, and the PGN export.

**`reasons`** (a running trace of what fired): `great:unique_nonobvious`, `brilliant:sacrifice`, `brilliant:mate_initiation`, `legendary:pawn_defiance`, `miss:squandered_gift`, `miss:missed_draw`, `miss:missed_forced_mate`, `stale_eval`.

**`suppressedSpecials`** (why a Great was refused): `great_suppressed_recapture`, `great_suppressed_free_material`, `great_suppressed_obvious_save`, `great_suppressed_near_forced`, `great_suppressed_non_unique_draw`, `great_suppressed_draw_unknown`, `great_suppressed_already_winning`, `great_suppressed_missing_second_best`, `great_suppressed_no_position`, `great_suppressed_no_engine`, `great_suppressed_illegal_move`, and the losing-side floor codes `great_suppressed_still_worse`, `great_suppressed_still_losing`, `great_suppressed_still_mated`. (There is no `great_suppressed_in_check`; the in-check gate was removed. The old `great_suppressed_dead_draw` was replaced by the two draw codes above when the draw-resource model shipped.)

**`reconciled`** (Stage 2 only): when `reconcileGame` demotes a badge in review, it stamps the record with `{fromSpecial, fromReason, rule, episodeId, anchorMoveIndex}`, where `rule` is `mate_episode_dedup` or `draw_repetition`. This is the audit trail for any live-versus-review divergence.

### Live debugging
Set `window.GRADE_DEBUG = true` in the browser console, then run analysis. Every move logs its full picture: ply, move, grade, special, modifiers, flags, reasons, suppressions, and a debug block with `evalBefore`, `evalAfter`, `prevEvalCp`, `secondBestCp`, `uniquenessGap`, `cpl`, and `legalCount`. This is the fast way to answer "why did this move get that label."

### The stale-evaluation self-guard
Before grading, the classifier checks that applying the played move to the "before" position actually produces the "after" position. If a cached evaluation is stale or misaligned, the move is not classified at all rather than graded wrongly.

---

## 12. Quick reference: the tuning knobs

All of these live in [`static/js/move_classifier.js`](../static/js/move_classifier.js).

| Knob | Current value | Effect of raising it |
|---|---|---|
| Excellent cutoff | CPL ≤ 25 | more moves counted Excellent |
| Good cutoff | CPL ≤ 40 | more moves counted Good |
| Inaccuracy cutoff | CPL ≤ 80 | fewer Mistakes |
| Mistake cutoff | CPL ≤ 250 | fewer Blunders |
| Winning-held floor | evalBefore ≥ 600, after ≥ 400 | dampening kicks in only when further ahead |
| Great: uniqueness gap | ≥ 80 cp | raise to make Great rarer and more unique |
| Great: cleanup cutoff | **second-best** eval < 200 | suppresses Great when even the 2nd-best move keeps you clearly winning; raise it to allow Great in more won positions |
| Prestige floor (`PRESTIGE_MIN_AFTER_CP`) | humanAfter ≥ -80 | raise toward 0 to reserve the "!" for moves that leave you closer to level; there is deliberately no CPL gate on Great (playedWasTop already implies zero loss) |
| Miss: opponent gift | ≥ 100 cp | how big a handed chance must be |
| Miss: minimum loss | CPL ≥ 80 | how badly you must have squandered it |
| Miss: minimum edge | evalBefore ≥ 80 | you must have had a real advantage |
| Live Great switch | `SHOW_GREAT_LIVE = true` | set false to hide Great during live play (post-game unaffected) |
| Brilliant / Legendary switches | `SHOW_BRILLIANT = true`, `SHOW_LEGENDARY = true` | one-line kill switches; set false to return a tier to shadow (computed, logged, not badged) |
| Sacrifice trigger | `SACRIFICE_MIN_CP = 200`, `SACRIFICE_TOLERANCE_CP = 50` | min net material a sacrifice must offer, and how far from best it may be |
| Pawn defiance | `PAWN_DEFIANCE_TOLERANCE_CP = 100` | generous near-top allowance for the Legendary shape |

When you change any of these, run the fixtures (`node static/js/move_classifier.test.js`) to confirm the calibrated cases still behave: `Ne4` and `Bd7` stay not-Great (attacked-piece save), `Kf8` and `Kf1` stay Great, `Bxa4` stays suppressed as free material.

---

## 13. One-line glossary

- **cp / centipawn:** engine score unit, 100 cp is about one pawn.
- **CPL:** centipawn loss, how much your move cost, the basis of the grade.
- **evalBefore / evalAfter:** engine scores before and after your move (opposite points of view).
- **standing:** where the game sits after your move, shown as a plain sentence.
- **grade:** the objective accuracy label (Best through Blunder).
- **special / annotation:** the optional story label (Great, Miss).
- **uniqueness gap:** how much better the best move is than the second-best.
- **guardrail:** a rule that cancels Great when the move was obvious.
- **fail-closed:** when in doubt, refuse the special label rather than risk a false one.
