// ============================================================================
// move_classifier.js — the single move grader shared by live commentary AND
// post-game analysis, on both game.html and games.html.
//
// Pure logic, no DOM. Exposes window.MoveGrader (and module.exports for node
// fixture tests). Uses the global `Chess` (chess.js 0.10.x) for the obviousness
// checks; must be loaded AFTER chess.min.js and BEFORE game.js / the inline
// review script.
//
// TWO-DIMENSIONAL RESULT:
//   grade    — objective loss: best/excellent/good/inaccuracy/mistake/blunder
//   special  — contextual annotation: "great" / "miss" / null
//   modifiers— ["forced"] etc. (Forced is a modifier, never a grade/special)
// displayGrade = special || grade is a UI-only convenience; statistics must
// keep counting the objective `grade` and tally `special` separately.
// ============================================================================
(function () {
  "use strict";

  // ---- shared vocabulary (exported so both surfaces render identically) -----
  var QUALITY_LEAD = {
    best:       "Best move.",
    excellent:  "Excellent.",
    good:       "Solid.",
    inaccuracy: "Inaccuracy.",
    mistake:    "Mistake.",
    blunder:    "Blunder.",
  };
  var STANDING_TAIL = {
    mating:  "You have a forced mate.",
    winning: "You're winning.",
    better:  "You hold the edge.",
    level:   "The position is about level.",
    worse:   "You're slightly worse.",
    losing:  "You're losing.",
    mated:   "You're getting mated.",
  };
  // Modest wording on purpose (see plan trust-safeguards): "Great find.", never
  // "Brilliant" — Brilliant/sacrifice validation is deferred to the server.
  var SPECIAL_LEAD = {
    legendary: "Legendary.",
    brilliant: "Brilliant.",
    great: "Great find.",
    miss:  "Missed chance.",
  };
  // Reason-code -> human label (the second layer of a two-layer verdict). Only
  // what the current evidence proves: squandered_gift is "Missed Opportunity",
  // NOT "Missed Win" (a >= +0.80 eval does not prove a win existed).
  var SPECIAL_REASON_LABEL = {
    missed_forced_mate: "Missed Mate",
    squandered_gift:    "Missed Opportunity",
    missed_draw:        "Missed Draw",
    unique_draw_resource: "Unique Draw",
    outpost_knight: "Outpost",
    outpost_minor:  "Outpost",
    piece_offer:    "Into the Fire",
  };
  var SYMBOLS = {
    best: "", excellent: "", good: "✓", inaccuracy: "?!",
    mistake: "?", blunder: "??", great: "!", miss: "✗",
    brilliant: "!!", legendary: "★",
  };
  var COLORS = {
    best: "#2e7d32", excellent: "#43a047", good: "#7cb342",
    inaccuracy: "#f9a825", mistake: "#ef6c00", blunder: "#c62828",
    great: "#00838f", miss: "#e65100",
    brilliant: "#1abc9c", legendary: "#d4af37",
    default: "rgba(118,150,86,0.5)",
  };

  // Losing-side prestige floor (Section 2.1 of the Brilliant spec). A prestige
  // annotation (great now; brilliant / legendary later) is reserved for moves
  // that leave the player at least roughly level. Below this, the move keeps its
  // objective grade but loses the "!".
  var PRESTIGE_MIN_AFTER_CP = -80;

  // Brilliant / Legendary go LIVE: promoted into `special` and badged. Set false
  // to return either tier to shadow (computed + logged, no badge). Triggers built:
  // Brilliant = mate-initiation + sacrifice; Legendary = a verified piece offer.
  var SHOW_BRILLIANT = true;
  var SHOW_LEGENDARY = true;

  // Sacrifice tuning (Brilliant spec Section 3).
  var SACRIFICE_MIN_CP = 200;          // min material a sacrifice must put on offer (>= ~a minor)
  var SACRIFICE_TOLERANCE_CP = 50;     // near-best allowance for a sacrifice (Refinement A)
  var OUTPOST_TOLERANCE_CP = 20;       // near-best allowance for a positional outpost Brilliant (0.2)

  // ---- Legendary, overhauled 2026-09-27 -------------------------------------
  // Replaces the old two-pawn "pawn defiance" trigger outright. Owner-settled
  // parameters; see docs/move-grading.md for the whole ruleset.
  //
  //   trigger   knight / bishop / rook / queen, NON-capture, NON-check, landing
  //             where at least ONE enemy pawn can legally take it
  //   exposure  the offer must cost real material relative to the position
  //             BEFORE the move (pawn-capturable is geometry, not economics)
  //   near-best within 0.3 of the engine's best
  //   floor     non-losing after the move. This is NOT a "meaningful advantage"
  //             bar: a sound offer that only reaches equality still counts.
  //
  // The remaining gates need an engine (capture-branch material persistence,
  // best-defence promotion / short-mate exclusions, a deep near-best confirm).
  // Those cannot run reproducibly in a browser -- not because a browser is slow,
  // but because a time budget makes the verdict machine-dependent and a WASM
  // build at a different Stockfish version disagrees outright (SF18 ranked the
  // Qg3 corpus case ninth; SF19 ranks it first). Badges appear in newspaper back
  // issues that never change, so verification belongs on the pinned binary that
  // graded the corpus. classify() therefore NEVER promotes Legendary on its own:
  // it emits a candidate and waits for input.legendaryVerdict from
  // scripts/grading/verify_legendary.py. Until then the move keeps whatever
  // grade and badge it independently earned.
  var LEGENDARY_TOLERANCE_CP = 30;     // within 0.3 of best
  var LEGENDARY_MIN_AFTER_CP = 0;      // non-losing floor (mover POV, after the move)
  var LEGENDARY_MIN_EXPOSURE_CP = 200; // the offer must cost >= a piece for a pawn

  // How much a move may cost and still be excused for being in the opening book.
  // 0.8 pawns, which is also the inaccuracy/mistake boundary in the ladder below,
  // so the rule is simply: the book softens an inaccuracy, never a mistake.
  // Being in the book is evidence about what people PLAY, not a claim that a
  // move is sound -- a popular line can still drop a pawn, and this is the line
  // past which we say so. Measured: only 0.6% of book opening moves exceed it.
  var BOOK_TOLERANCE_CP = 80;

  // Draw-resource signal (replaces the brittle evalBefore === 0 dead-draw veto).
  // secondBestCp proves UNIQUENESS, not staleness or difficulty, so the states are
  // named for what the evidence actually shows. #1 tuning knob is DRAW_EPS.
  var DRAW_EPS = 20;              // |evalBefore| <= 20cp => "~drawn" context
  var DRAW_CLEAR_LOSS_CP = 175;   // second-best <= -175 => runner-up clearly loses  (unique)
  var DRAW_CLEAR_HOLD_CP = 100;   // second-best >= -100 => runner-up still holds     (non_unique)
  // between -100 and -175 => "unknown" (hysteresis gap -> no draw badge this release)

  // ---- small helpers --------------------------------------------------------
  function num(v, d) { return (typeof v === "number" && !isNaN(v)) ? v : d; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

  function _Chess() {
    if (typeof Chess !== "undefined") return Chess;
    if (typeof window !== "undefined" && window.Chess) return window.Chess;
    if (typeof global !== "undefined" && global.Chess) return global.Chess;
    return null;
  }

  // The opening book, if one has been loaded. Optional by design: with no book
  // present every lookup returns null and grading behaves exactly as it did
  // before the book existed.
  function _Book() {
    if (typeof OpeningBook !== "undefined") return OpeningBook;
    if (typeof window !== "undefined" && window.OpeningBook) return window.OpeningBook;
    if (typeof global !== "undefined" && global.OpeningBook) return global.OpeningBook;
    return null;
  }

  // Games in the book that played this move here; 0 when unknown or no book.
  // A caller may also pass input.book = {games: n} to override the lookup,
  // which is how the paper pipeline reuses a book it has already consulted.
  function _bookGames(input, playedUci) {
    if (input.book && typeof input.book.games === "number") return input.book.games;
    var B = _Book();
    if (!B || !B.games || !input.beforeFen || !playedUci) return 0;
    try { return B.games(input.beforeFen, playedUci) || 0; } catch (e) { return 0; }
  }

  // "cp 34" / "mate 3" / number -> centipawns (mate clamped like the engine).
  function scoreToCp(score) {
    if (typeof score === "number") return isNaN(score) ? null : score;
    if (typeof score !== "string") return null;
    var s = score.trim();
    if (s.indexOf("cp ") === 0) { var n = parseInt(s.slice(3), 10); return isNaN(n) ? null : n; }
    if (s.indexOf("mate ") === 0) { var m = parseInt(s.slice(5), 10); if (isNaN(m)) return null; return m > 0 ? 10000 : -10000; }
    var f = parseInt(s, 10); return isNaN(f) ? null : f;
  }

  // Signed mate distance from an eval string, or null. >0 side-to-move mates.
  function _parseMate(evalStr) {
    if (typeof evalStr === "string" && evalStr.indexOf("mate ") === 0) {
      var n = parseInt(evalStr.slice(5), 10);
      return isNaN(n) ? null : n;
    }
    return null;
  }

  function _legalCount(fen) {
    var C = _Chess(); if (!C) return 99;
    try { return new C(fen).moves().length; } catch (e) { return 99; }
  }

  // Player-POV standing after the move (centipawns, their POV).
  function _standing(humanAfterCp) {
    if (humanAfterCp >= 9000) return "mating";
    if (humanAfterCp <= -9000) return "mated";
    if (humanAfterCp >= 250) return "winning";
    if (humanAfterCp >= 80) return "better";
    if (humanAfterCp > -80) return "level";
    if (humanAfterCp > -250) return "worse";
    return "losing";
  }

  // Result-class rank (loss < equal < winning) using ±150 bands, consistent
  // with the live commentary's _liveResultClass. Drives the Miss drop check.
  function _resultRank(cp) { return cp >= 150 ? 2 : (cp <= -150 ? 0 : 1); }

  // Draw-resource state for a position that is ~drawn with best play. Returns one
  // of: "unique" (only the best move holds; every other move loses -> a real
  // defensive find), "non_unique" (several moves hold -> ordinary), "unknown"
  // (data absent/malformed/mate-valued, or the runner-up sits in the hysteresis
  // gap -> fail closed, no draw badge), or "not_draw" (a clear edge -> normal
  // flow). It proves UNIQUENESS only; downstream obviousness gates still decide
  // difficulty, and true staleness needs cross-ply history (deferred).
  function _drawResource(evalBefore, secondBestCp, evalBeforeKnown, secondBestKnown, beforeMate) {
    if (!evalBeforeKnown) return "unknown";                    // also covers evalBefore defaulted to 0
    if (Math.abs(evalBefore) > DRAW_EPS) return "not_draw";
    if (Number.isFinite(beforeMate)) return "unknown";         // mate-valued -> cp signal unreliable
    if (!secondBestKnown) return "unknown";                    // no MultiPV-2 -> fail closed
    if (secondBestCp <= -DRAW_CLEAR_LOSS_CP) return "unique";
    if (secondBestCp >= -DRAW_CLEAR_HOLD_CP) return "non_unique";
    return "unknown";                                          // hysteresis gap
  }

  // Applying `uci` to beforeFen must reproduce afterFen (positions only) —
  // guards against stale / misaligned cached evals.
  function _fenBrackets(beforeFen, uci, afterFen) {
    var C = _Chess(); if (!C) return true; // can't verify -> don't block
    try {
      var c = new C(beforeFen);
      if (!c.move(uci, { sloppy: true })) return false;
      return c.fen().split(" ").slice(0, 4).join(" ") ===
             afterFen.split(" ").slice(0, 4).join(" ");
    } catch (e) { return false; }
  }

  // { isCapture, givesCheck, piece } for the played move, or null if illegal.
  function _describeMove(fen, uci) {
    var C = _Chess(); if (!C) return null;
    try {
      var c = new C(fen);
      var m = c.move(uci, { sloppy: true });
      if (!m) return null;
      return {
        isCapture: (m.flags.indexOf("c") !== -1 || m.flags.indexOf("e") !== -1),
        givesCheck: c.in_check(), // after the move the opponent is to move
        piece: m.piece,           // "p","n","b","r","q","k" (lowercase, side-agnostic)
      };
    } catch (e) { return null; }
  }

  // Does the side to move have any legal KING move (an "escape square")? Used by
  // the near-forced guard. FAIL OPEN: on any trouble report true, so an error
  // never silently suppresses a Great.
  function _kingHasLegalMove(fen) {
    var C = _Chess(); if (!C) return true;
    try {
      var moves = new C(fen).moves({ verbose: true });
      for (var i = 0; i < moves.length; i++) if (moves[i].piece === "k") return true;
      return false;
    } catch (e) { return true; }
  }

  // After the played capture, can the opponent recapture on the target square?
  // No recapture => the capture won free material (an obvious grab, not a great
  // idea). A recapture => it was a trade / tension release, where timing or
  // piece-choice can still be great, so we leave those eligible.
  // FAIL CLOSED: any trouble => report "no recapture" so the grab is suppressed.
  function _opponentCanRecapture(beforeFen, uci) {
    var C = _Chess(); if (!C) return false;
    try {
      var c = new C(beforeFen);
      var m = c.move(uci, { sloppy: true });
      if (!m) return false;
      var target = uci.slice(2, 4);
      var moves = c.moves({ verbose: true }); // opponent is now to move
      for (var i = 0; i < moves.length; i++) {
        if (moves[i].to === target &&
            (moves[i].flags.indexOf("c") !== -1 || moves[i].flags.indexOf("e") !== -1)) {
          return true;
        }
      }
      return false;
    } catch (e) { return false; }
  }

  // Was the moved piece under attack before the move? chess.js 0.10.x has no
  // isAttacked, so flip side-to-move (clear en-passant) and look for a capture
  // onto the from-square. FAIL CLOSED: any trouble -> treat as attacked (which,
  // combined with quiet+no-check, suppresses Great — the conservative side).
  function _movedPieceWasAttacked(beforeFen, uci) {
    var C = _Chess(); if (!C) return true;
    try {
      var fromSq = uci.slice(0, 2);
      var parts = beforeFen.split(" ");
      parts[1] = (parts[1] === "w") ? "b" : "w";
      parts[3] = "-";
      var flipped = parts.join(" ");
      var c = new C();
      if (!c.load(flipped)) return true;
      var moves = c.moves({ verbose: true });
      for (var i = 0; i < moves.length; i++) {
        if (moves[i].to === fromSq &&
            (moves[i].flags.indexOf("c") !== -1 || moves[i].flags.indexOf("e") !== -1)) {
          return true;
        }
      }
      return false;
    } catch (e) { return true; }
  }

  // ---- Miss: opponent handed you a chance you squandered --------------------
  function _detectMiss(input, ctx) {
    if (ctx.allowedMate) return { miss: false };
    if (ctx.deliversMate) return { miss: false };   // a move that delivers checkmate is never a Miss
    if (ctx.playedWasTop) return { miss: false };
    // Missed forced mate runs BEFORE the winningHeld gate: overlooking a forced
    // mate is a Miss even when the player is left overwhelmingly winning.
    //
    // KNOWN LIMIT (measured 2026-09-01). This cannot distinguish a mate that was
    // genuinely thrown away from one that is merely SLOWER and has fallen off the
    // search horizon: both arrive as `mate N` before and a large cp after. The
    // corpus holds one of each with opposite expected verdicts, on identical inputs
    // (`missed mate while still +9` -> Miss; `slower_mate_preserved` -> no Miss), so
    // no threshold here can separate them. Fixing it needs better evidence, not a
    // better rule: when beforeMate > 0 and the after-search reports no mate, probe
    // the after-position for a mate and pass the answer in as an input.
    if (ctx.beforeMate !== null && ctx.beforeMate > 0 &&
        !(ctx.afterMate !== null && ctx.afterMate < 0)) {
      return { miss: true, reason: "missed_forced_mate" };
    }
    if (ctx.winningHeld) return { miss: false };
    // Missed draw: the position was a UNIQUE draw (only the best move holds) and
    // the player threw it into a loss. The losing-side saving-resource case the
    // squandered-gift path (which needs a prior edge) never covered.
    if (ctx.beforeMate === null && ctx.drawResource === "unique" &&
        _resultRank(ctx.humanAfter) === 0) {
      return { miss: true, reason: "missed_draw" };
    }
    if (typeof input.prevEvalCp !== "number") return { miss: false };
    // opponentGift = how much the opponent's previous move worsened THEIR
    // position (prevEvalCp is opponent POV two plies back; evalBefore is your
    // POV after their move). Positive = they handed you something.
    var opponentGift = Math.max(0, ctx.evalBefore + input.prevEvalCp);
    if (opponentGift < 100) return { miss: false };
    if (ctx.cpl < 80) return { miss: false };
    if (ctx.evalBefore < 80) return { miss: false };            // you had a real edge to squander
    if (_resultRank(ctx.evalBefore) <= _resultRank(ctx.humanAfter)) return { miss: false };
    return { miss: true, reason: "squandered_gift" };
  }

  // ---- Great: uniqueness AND non-obviousness (fail-closed) ------------------
  function _detectGreat(input, ctx) {
    if (!ctx.playedWasTop) return { great: false };
    // NOTE: no cpl gate here. playedWasTop already means the player chose the
    // engine's #1 move, so cpl is 0 by definition. A measured cpl > 0 is pure
    // eval-noise (the before-ply and after-ply searches disagreeing on the same
    // move, common in sharp/won-endgame positions) and must not block a Great.
    // Removing this only affects noise cases; it can never mint a false Great
    // (the move is still the unique-best, gap-verified, gate-passing top move).
    if (ctx.legalCount <= 1) return { great: false };            // forced -> never great
    // Draw context: only a UNIQUE draw-save (the best move holds while every other
    // move loses) is a genuine find. A non-unique or unconfirmable drawn position
    // is just correct play, so a fortress must not rain Greats. Replaces the old
    // brittle `evalBefore === 0` veto with the second-best-move evidence (states
    // computed once in classify). "unique" falls through to the gap/obviousness
    // logic below (its gap is already >= ~175); "not_draw" is normal flow.
    if (ctx.drawResource === "non_unique")
      return { great: false, suppressed: "great_suppressed_non_unique_draw" };
    if (ctx.drawResource === "unknown")
      return { great: false, suppressed: "great_suppressed_draw_unknown" };
    if (typeof input.secondBestCp !== "number")
      return { great: false, suppressed: "great_suppressed_missing_second_best" };
    // "Already winning" = CLEANUP, not a find. The honest test is the SECOND-best
    // move: if even that keeps you clearly winning (>= 200cp), then finding the
    // very best move wasn't decisive. Keyed on 2nd-best (NOT the best/position
    // eval) so a precise only-move that turns a lost/equal position into a win
    // still qualifies (its 2nd-best is bad). Also handles mate scores naturally.
    if (input.secondBestCp >= 200)
      return { great: false, suppressed: "great_suppressed_already_winning" };
    var gap = ctx.evalBefore - input.secondBestCp;               // both mover-POV
    if (gap < 80) return { great: false };                       // not unique enough
    if (!input.beforeFen || !input.playedUci)
      return { great: false, suppressed: "great_suppressed_no_position" };
    if (!_Chess())
      return { great: false, suppressed: "great_suppressed_no_engine" }; // can't verify obviousness

    // Near-forced position: fewer than 4 legal moves AND the king has no legal
    // move of its own. With so little choice and no king maneuver available, a
    // large gap only means the alternatives are bad, so the best move is obvious
    // rather than a find (e.g. Be7 blocking Rxe5+ when the only other move, Qe7,
    // hangs the queen). A king that CAN move is exempt, because choosing the one
    // safe or winning king square among several is a genuine find (Kf1; a king
    // with three escape squares where only one holds).
    if (ctx.legalCount < 4 && !_kingHasLegalMove(input.beforeFen))
      return { great: false, suppressed: "great_suppressed_near_forced" };

    // NOTE: there is deliberately NO in-check gate. Responding to a check is not
    // inherently obvious. A king threading to the one safe square (Kf1), or a
    // non-attacked piece interposing, can be a genuine find. Obviousness is
    // judged on the MOVE, not the position: the attacked-piece-save gate below
    // catches a hanging piece that saves itself (the Bd7 case), while excluding
    // the king (a king is never saved for material, only steered to safety).

    // Recapture on the square the opponent just captured.
    if (input.prevMoveWasCapture && input.prevMoveUci &&
        input.playedUci.slice(2, 4) === input.prevMoveUci.slice(2, 4))
      return { great: false, suppressed: "great_suppressed_recapture" };

    var mv = _describeMove(input.beforeFen, input.playedUci);
    if (!mv) return { great: false, suppressed: "great_suppressed_illegal_move" }; // fail closed

    // Grab of free material (the Bxa4 case): a quiet capture the opponent can't
    // recapture is an obvious material win, not a great idea. Captures INTO a
    // defended square (recapture available) are trades/tension where precision
    // can still be great, so those are left eligible.
    if (mv.isCapture && !mv.givesCheck &&
        !_opponentCanRecapture(input.beforeFen, input.playedUci))
      return { great: false, suppressed: "great_suppressed_free_material" };

    // Obvious attacked-piece save (the Ne4 and Bd7 cases): the moved piece was
    // attacked AND the move is quiet AND gives no check. A tactical resource that
    // moves an attacked piece with force (capture/check) is NOT suppressed here.
    // The KING is excluded: its from-square counts as "attacked" whenever it is
    // in check, but escaping check to the one safe square (Kf1) is a find, not a
    // material save. So a king move out of check stays Great-eligible.
    if (mv.piece !== "k" && !mv.isCapture && !mv.givesCheck &&
        _movedPieceWasAttacked(input.beforeFen, input.playedUci))
      return { great: false, suppressed: "great_suppressed_obvious_save" };

    return { great: true };
  }

  // ---- Brilliant obviousness gate (standalone) ------------------------------
  // The obviousness gates only, evaluated independently of the uniqueness/cleanup
  // logic in _detectGreat (which short-circuits and can hide a hard gate behind a
  // soft one). "All Brilliant triggers run behind these gates." The cleanup /
  // already-winning filter is deliberately NOT here: it is waived for wow-triggers
  // (Refinement B). Returns the failing gate name, or null if the move passes.
  function _obviousnessGate(input, ctx) {
    if (ctx.drawResource === "non_unique" || ctx.drawResource === "unknown") return "non_unique_draw";
    if (ctx.legalCount < 4 && !_kingHasLegalMove(input.beforeFen)) return "near_forced";
    if (input.prevMoveWasCapture && input.prevMoveUci &&
        input.playedUci.slice(2, 4) === input.prevMoveUci.slice(2, 4)) return "recapture";
    var mv = _describeMove(input.beforeFen, input.playedUci);
    if (!mv) return "illegal_move";                                  // fail closed
    if (mv.isCapture && !mv.givesCheck &&
        !_opponentCanRecapture(input.beforeFen, input.playedUci)) return "free_material";
    if (mv.piece !== "k" && !mv.isCapture && !mv.givesCheck &&
        _movedPieceWasAttacked(input.beforeFen, input.playedUci)) return "attacked_save";
    return null;
  }

  // ---- Brilliant trigger: mate initiation (Section 3 + Refinement C) --------
  // The move CREATES a forced mate for the mover (afterMate < 0 => opponent is
  // being mated after the move) and the mover did NOT already have a forced mate
  // before it (initiation, not continuation). A created mate-in-1 needs a
  // co-signal (sacrifice / hidden), which is not built yet, so it is flagged but
  // does not qualify alone. Returns null when the move creates no mate.
  function _detectMateInitiation(afterMate, beforeMate) {
    if (afterMate === null || afterMate >= 0) return null;   // mover created no mate
    var mateDistance = Math.abs(afterMate);
    return {
      continuation: (beforeMate !== null && beforeMate > 0),   // already had a mate -> not a new brilliancy
      mateDistance: mateDistance,
      needsCoSignal: mateDistance <= 1,                        // mate-in-1 obvious-mate guard
    };
  }

  var PIECE_VAL = { p: 100, n: 300, b: 300, r: 500, q: 900, k: 0 };

  // ---- Brilliant trigger: sacrifice (client-side, lite one-level SEE) --------
  // Material (cp) the opponent can win by LEGALLY capturing the just-moved piece
  // on its destination: victim value minus the mover's recapture (0 if the square
  // is undefended). Legal captures only, so a discovered-check shield (opponent in
  // check, cannot take) or a fully-pinned attacker does not count. Only minor-or-
  // better victims. We deliberately do NOT reason about whether the opponent should
  // accept (per the pawn-defiance doctrine): the substance is "real material is on
  // offer" and the near-best gate (in classify) supplies soundness. Returns 0 when
  // nothing is offered. FAIL SAFE: any trouble returns 0 (never a false sacrifice).
  function _sacrificeOffered(beforeFen, uci) {
    var C = _Chess(); if (!C) return 0;
    try {
      var c = new C(beforeFen);
      var m = c.move(uci, { sloppy: true });
      if (!m) return 0;
      var dest = uci.slice(2, 4);
      var victimVal = PIECE_VAL[m.piece] || 0;
      if (victimVal < 300) return 0;                          // only minor-or-better sacrifices
      // What the move itself captured: a sacrifice is the NET material given up,
      // so an even trade (Nxe5 then Rxe5) nets zero and is NOT a sacrifice.
      var capturedVal = m.captured ? (PIECE_VAL[m.captured] || 0) : 0;
      var caps = c.moves({ verbose: true });                  // opponent (now to move) legal moves
      var cheapest = null, cheapestMove = null;
      for (var i = 0; i < caps.length; i++) {
        if (caps[i].to === dest &&
            (caps[i].flags.indexOf("c") !== -1 || caps[i].flags.indexOf("e") !== -1)) {
          var av = PIECE_VAL[caps[i].piece] || 0;
          if (cheapest === null || av < cheapest) { cheapest = av; cheapestMove = caps[i]; }
        }
      }
      if (cheapest === null) return 0;                        // not legally capturable
      // One level of exchange: opponent takes with cheapest attacker; can the mover recapture?
      var c2 = new C(beforeFen);
      if (!c2.move(uci, { sloppy: true })) return 0;
      if (!c2.move({ from: cheapestMove.from, to: cheapestMove.to, promotion: cheapestMove.promotion })) return 0;
      var defended = c2.moves({ verbose: true }).some(function (r) {
        return r.to === dest && (r.flags.indexOf("c") !== -1 || r.flags.indexOf("e") !== -1);
      });
      return victimVal - capturedVal - (defended ? cheapest : 0);
    } catch (e) { return 0; }
  }

  // ---- Legendary trigger: the piece offer (overhauled 2026-09-27) -------------
  // A knight, bishop, rook or queen MOVES (no capture, no check) to a square where
  // at least ONE enemy pawn can LEGALLY capture it, and being taken would cost real
  // material measured against the position BEFORE the move.
  //
  // Why the baseline matters: "the mover ends up behind" is the wrong question. A
  // player already a rook ahead who offers a bishop is still ahead, and would fail
  // a test that asks whether they are losing on material. The quantity is the DELTA
  // from the pre-move balance, kept in material points and never mixed with the
  // engine evaluation.
  //
  // The legal-capture clause makes it a genuine dare: it excludes a discovered
  // check for free (no pawn capture is legal while the king is in check) and
  // all-pinned shields.
  //
  // ONE meaningful offer triggers the analysis; the VERIFIER then checks EVERY legal
  // pawn capture for soundness, which is why all of them travel in the evidence.
  //
  // The exchange walk here is one level deep, the same lite SEE `_sacrificeOffered`
  // uses, and it is a cheap sanity filter rather than the discriminator: on an empty
  // square a pawn taking a minor is already a ~200cp loss, so this rarely rejects.
  // What actually separates an offer from a trade, or from a tactic that wins the
  // material straight back, is the verifier's capture-branch persistence test.
  //
  // Returns evidence { piece, to, exposureCp, pawnCaptures[] } or null.
  // FAIL SAFE: any trouble returns null (never a false Legendary).
  function _legendaryOffer(beforeFen, uci) {
    var C = _Chess(); if (!C) return null;
    try {
      var c = new C(beforeFen);
      var m = c.move(uci, { sloppy: true });
      if (!m) return null;
      if (m.flags.indexOf("c") !== -1 || m.flags.indexOf("e") !== -1) return null;  // non-capture
      if (c.in_check()) return null;                                                // non-check
      var val = PIECE_VAL[m.piece] || 0;
      if (val < 300) return null;                              // knight, bishop, rook or queen
      var dest = uci.slice(2, 4);

      // Every legal enemy pawn capture of the destination square.
      var legal = c.moves({ verbose: true });
      var pawnMoves = [];
      for (var i = 0; i < legal.length; i++) {
        var lm = legal[i];
        if (lm.to !== dest || lm.piece !== "p") continue;
        if (lm.flags.indexOf("c") === -1 && lm.flags.indexOf("e") === -1) continue;
        pawnMoves.push(lm);
      }
      if (!pawnMoves.length) return null;                      // not legally pawn-capturable

      // Per branch: what the offer costs the mover against the pre-move baseline.
      // The mover loses the moved piece and wins back only what a recapture on that
      // square takes (the capturing pawn, or the piece it promoted to).
      var branches = [], worst = null;
      for (i = 0; i < pawnMoves.length; i++) {
        var pm = pawnMoves[i];
        var c2 = new C(beforeFen);
        if (!c2.move(uci, { sloppy: true })) return null;
        var taken = c2.move({ from: pm.from, to: pm.to, promotion: pm.promotion });
        if (!taken) continue;
        var regain = taken.promotion ? (PIECE_VAL[taken.promotion] || 100) : 100;
        var canRecapture = c2.moves({ verbose: true }).some(function (r) {
          return r.to === dest && (r.flags.indexOf("c") !== -1 || r.flags.indexOf("e") !== -1);
        });
        var lossCp = val - (canRecapture ? regain : 0);
        branches.push({ uci: pm.from + pm.to + (pm.promotion || ""), lossCp: lossCp });
        if (worst === null || lossCp > worst) worst = lossCp;
      }
      if (worst === null || worst < LEGENDARY_MIN_EXPOSURE_CP) return null;
      return { piece: m.piece, to: dest, exposureCp: worst, pawnCaptures: branches };
    } catch (e) { return null; }
  }

  // Positional outpost Brilliant (the "octopus" motif): a KNIGHT to the opponent's
  // 6th rank, or any MINOR (knight or bishop) to the opponent's 7th, played as a
  // NON-capture, NON-CHECK (a check is the obvious first move, never a positional
  // find), NOT supported by a friendly pawn, AND landing DIRECTLY IN FRONT of
  // an enemy major (queen or rook) on the same file, blockading it. That last
  // condition is the rarity driver (aug4: 44% of games -> 2.8% with it). Returns the
  // reason tag, else null. The near-best
  // gate (OUTPOST_TOLERANCE_CP) and the standard obviousness gates are applied by
  // the caller. Rank is relative to the mover: White 6th=rank6 / 7th=rank7,
  // Black 6th=rank3 / 7th=rank2.
  function _outpostMove(beforeFen, uci) {
    var C = _Chess(); if (!C) return null;
    try {
      var c = new C(beforeFen);
      var m = c.move(uci, { sloppy: true });
      if (!m) return null;
      if (m.flags.indexOf("c") !== -1 || m.flags.indexOf("e") !== -1) return null; // no capture
      if (c.in_check()) return null;                                                // no checks: a check is the first move anyone looks at
      if (m.piece !== "n" && m.piece !== "b") return null;                          // knight or bishop
      // Full material: the outpost bites hardest when NOTHING has been traded yet
      // (both anchors are full-piece middlegames). Require each side to still hold
      // its whole complement of minors and majors -- Q1 R2 B2 N2. A non-capture move
      // does not change material, so count the placement field of beforeFen.
      var _place = String(beforeFen).split(" ")[0];
      var _cnt = function (ch) { return _place.split(ch).length - 1; };
      if (_cnt("Q") !== 1 || _cnt("R") !== 2 || _cnt("B") !== 2 || _cnt("N") !== 2 ||
          _cnt("q") !== 1 || _cnt("r") !== 2 || _cnt("b") !== 2 || _cnt("n") !== 2) return null;
      var dest = uci.slice(2, 4);
      var rank = parseInt(dest.charAt(1), 10);
      var moverWhite = (c.turn() === "b");                                          // mover just moved
      // The octopus flavor is a piece parked deep WITHOUT a humble pawn prop; a
      // pawn-supported square is a routine protected outpost, so reject it. Check
      // the two squares a friendly pawn would sit on to defend the destination.
      var f = dest.charCodeAt(0), rr = dest.charCodeAt(1);
      var supRank = String.fromCharCode(moverWhite ? rr - 1 : rr + 1);
      var moverColor = moverWhite ? "w" : "b";
      var supported = false;
      [f - 1, f + 1].forEach(function (ff) {
        if (ff < 97 || ff > 104) return;
        var pc = c.get(String.fromCharCode(ff) + supRank);
        if (pc && pc.type === "p" && pc.color === moverColor) supported = true;
      });
      if (supported) return null;                                                   // routine protected outpost
      // The unifying signal (octopus / Ba7): the minor plants DIRECTLY IN FRONT of
      // an enemy major (queen or rook) on the same file, blockading it. Nd3 sits in
      // front of the enemy queen on d2; Ba7 in front of the enemy rook on a8.
      var majRank = moverWhite ? rank + 1 : rank - 1;
      if (majRank < 1 || majRank > 8) return null;
      var majPc = c.get(dest.charAt(0) + majRank);
      var enemyColor = moverWhite ? "b" : "w";
      if (!(majPc && majPc.color === enemyColor && (majPc.type === "q" || majPc.type === "r"))) return null;
      // No attack on a major: if the moved piece, from its new square, hits an enemy
      // queen or rook, that is a fork/attack -- the first thing a player calculates,
      // never a subtle positional find (same spirit as the non-check gate). `c` is the
      // after-board; test the piece's own attack squares (f, rr = dest file/rank codes).
      var _hitsMaj = false;
      if (m.piece === "n") {
        [[1, 2], [2, 1], [2, -1], [1, -2], [-1, -2], [-2, -1], [-2, 1], [-1, 2]].forEach(function (o) {
          var nf = f + o[0], nr = rr + o[1];
          if (nf < 97 || nf > 104 || nr < 49 || nr > 56) return;
          var pc = c.get(String.fromCharCode(nf) + String.fromCharCode(nr));
          if (pc && pc.color === enemyColor && (pc.type === "q" || pc.type === "r")) _hitsMaj = true;
        });
      } else {
        [[1, 1], [1, -1], [-1, 1], [-1, -1]].forEach(function (o) {
          var ff = f, rk = rr;
          while (true) {
            ff += o[0]; rk += o[1];
            if (ff < 97 || ff > 104 || rk < 49 || rk > 56) break;
            var pc = c.get(String.fromCharCode(ff) + String.fromCharCode(rk));
            if (pc) { if (pc.color === enemyColor && (pc.type === "q" || pc.type === "r")) _hitsMaj = true; break; }
          }
        });
      }
      if (_hitsMaj) return null;                                                     // fork/attack on a major = obvious, not a positional find
      var sixth = moverWhite ? 6 : 3;
      var seventh = moverWhite ? 7 : 2;
      if (m.piece === "n" && rank === sixth) return "outpost_knight";
      if (rank === seventh) return "outpost_minor";                                 // knight or bishop to the 7th
      return null;
    } catch (e) { return null; }
  }

  // ---- the one grader -------------------------------------------------------
  // input = { evalBefore, evalAfter, evalBeforeStr, evalAfterStr, prevEvalCp,
  //           secondBestCp, bestUci, playedUci, beforeFen, afterFen,
  //           prevMoveUci, prevMoveWasCapture }
  // evalBefore = mover POV before the move; evalAfter = opponent POV after.
  function classify(input) {
    input = input || {};
    var evalBefore = num(input.evalBefore, 0);
    var evalAfter  = num(input.evalAfter, 0);
    var humanAfter = -evalAfter;
    var cpl = clamp(evalBefore + evalAfter, -500, 500);
    var playedUci = input.playedUci || "";
    var bestUci   = input.bestUci || "";
    var playedWasTop = !!bestUci && bestUci === playedUci;

    var reasons = [];
    var suppressedSpecials = [];

    // Stale / misaligned eval self-guard: if we can check the FENs and they
    // don't line up, refuse to classify (caller should show nothing).
    if (input.beforeFen && input.afterFen && playedUci &&
        !_fenBrackets(input.beforeFen, playedUci, input.afterFen)) {
      return {
        grade: null, special: null, modifiers: [], cpl: cpl, standing: null,
        displayGrade: null, flags: {}, reasons: ["stale_eval"],
        suppressedSpecials: [], betterUci: bestUci,
      };
    }

    var winningHeld = evalBefore >= 600 && humanAfter >= 400;
    var losingHeld  = evalBefore <= -600 && humanAfter <= -400;

    var afterMate  = _parseMate(input.evalAfterStr);   // >0 => opponent mates
    var beforeMate = _parseMate(input.evalBeforeStr);  // >0 => mover had mate; <0 => mover being mated
    var allowedMate = afterMate !== null && afterMate > 0 &&
                      !(beforeMate !== null && beforeMate < 0);

    // Does this move deliver checkmate? A terminal mate carries no ordinary afterMate
    // score (game over), so detect it from afterFen (side-to-move in check, no legal
    // replies). Threaded into the Miss detector: a mating move can never be a Miss.
    var deliversMate = false;
    if (input.afterFen) {
      var _Cmate = _Chess();
      if (_Cmate) {
        try {
          var _cm = new _Cmate(input.afterFen);
          if (_cm.in_check() && _cm.moves().length === 0) deliversMate = true;
        } catch (e) { /* fail safe: treat as not-mate */ }
      }
    }

    // Draw-resource state, computed ONCE and threaded into every detector so they
    // interpret the position identically (uses Number.isFinite on the raw inputs).
    var evalBeforeKnown = Number.isFinite(input.evalBefore);
    var secondBestKnown = Number.isFinite(input.secondBestCp);
    var drawResource = _drawResource(evalBefore, input.secondBestCp,
                                     evalBeforeKnown, secondBestKnown, beforeMate);

    var grade;
    if (allowedMate) grade = "blunder";
    else if (playedWasTop) grade = "best";
    else if (cpl <= 25) grade = "excellent";
    else if (cpl <= 40) grade = "good";
    else if (cpl <= 80) grade = winningHeld ? "good" : "inaccuracy";
    else if (cpl <= 250) grade = winningHeld ? "good" : "mistake";
    else grade = winningHeld ? "good" : (losingHeld ? "mistake" : "blunder");

    // ---- opening book -------------------------------------------------------
    // A move strong players actually play should not be called an error for a
    // couple of tenths. But being in the book is NOT a claim that a move is
    // good -- the book records what people play, including their collective
    // mistakes, and a popular line can still drop a pawn. So the book RAISES
    // the bar for flagging rather than removing it.
    //
    // The tolerance is 0.8 pawns, which is also the ladder's own
    // inaccuracy/mistake boundary above, so the rule reads simply: the book
    // can soften an inaccuracy, but a mistake stays a mistake.
    //
    // Measured over 2,160 opening plies at depth 12: only 0.6% of book moves
    // lose more than this, and every one of them was a genuine material loss
    // that the previous unbounded clamp was quietly forgiving (d3 at 127cp on
    // the strength of 5 games, Nd2 at 124cp on 2). Moves backed by 100+ games
    // never crossed it at all.
    //
    // Placed here for three reasons: after the stale-eval return so it cannot
    // be bypassed, after cpl is fixed so accuracy still counts the honest
    // loss, and before the specials block (which reads cpl, not grade) so
    // Great, Brilliant and Miss are unaffected.
    var bookGames = _bookGames(input, playedUci);
    if (bookGames && cpl <= BOOK_TOLERANCE_CP &&
        (grade === "inaccuracy" || grade === "mistake")) {
      grade = "good";
      reasons.push("book:" + bookGames);
    }

    var legalCount = input.beforeFen ? _legalCount(input.beforeFen) : 99;
    var modifiers = [];
    if (legalCount === 1) modifiers.push("forced");

    var standing = _standing(humanAfter);

    // ---- special annotation (Miss takes precedence over Great) ----
    var special = null;
    var miss = _detectMiss(input, {
      evalBefore: evalBefore, humanAfter: humanAfter, cpl: cpl,
      allowedMate: allowedMate, playedWasTop: playedWasTop,
      winningHeld: winningHeld, beforeMate: beforeMate, afterMate: afterMate,
      drawResource: drawResource, deliversMate: deliversMate,
    });
    if (miss.miss) { special = "miss"; reasons.push("miss:" + miss.reason); }

    if (!special) {
      var great = _detectGreat(input, {
        evalBefore: evalBefore, cpl: cpl, playedWasTop: playedWasTop,
        legalCount: legalCount, drawResource: drawResource,
      });
      if (great.great) { special = "great"; reasons.push("great:unique_nonobvious"); }
      else if (great.suppressed) { suppressedSpecials.push(great.suppressed); }
    }

    // ---- Brilliant + Legendary ----
    // Run behind the obviousness gates (cleanup waived, Refinement B) and the
    // prestige floor. Precedence when promoted: legendary > brilliant > great.
    // Both are attached to the result for telemetry even when not promoted.
    var brilliant = null, legendary = null;
    if (special !== "miss") {
      var mateInit = _detectMateInitiation(afterMate, beforeMate);
      var mateOk = !!mateInit && !mateInit.continuation && !mateInit.needsCoSignal;
      var sacCp = _sacrificeOffered(input.beforeFen, playedUci);
      var sacOk = sacCp >= SACRIFICE_MIN_CP && cpl <= SACRIFICE_TOLERANCE_CP;
      var offer = _legendaryOffer(input.beforeFen, playedUci);   // evidence or null
      var outpost = _outpostMove(input.beforeFen, playedUci); // "outpost_knight" | "outpost_minor" | null
      var outpostOk = !!outpost && cpl <= OUTPOST_TOLERANCE_CP;
      var offered = sacOk || !!offer;   // the moved piece is offered at its destination

      var bgate = _obviousnessGate(input, { evalBefore: evalBefore, legalCount: legalCount, drawResource: drawResource });
      // A sacrifice / pawn-defiance move OFFERS the piece at its destination, so
      // the attacked-piece-SAVE gate (which assumes moving an attacked piece TO
      // SAFETY) does not apply. Qg3 leaves c3 (attacked by a rook) for g3 (attacked
      // by two pawns): that is the brilliancy, not an obvious save.
      if (offered && bgate === "attacked_save") bgate = null;
      var floorOk = humanAfter >= PRESTIGE_MIN_AFTER_CP && !(afterMate !== null && afterMate > 0);
      var gatesOk = bgate === null && legalCount > 1 && floorOk;
      if (mateOk || sacOk || outpostOk) {
        var trig = mateOk ? "mate_initiation" : (sacOk ? "sacrifice" : outpost);
        brilliant = { trigger: trig, qualifies: gatesOk,
                      mateDistance: mateInit ? mateInit.mateDistance : null,
                      sacrificeCp: sacCp || null, gate: bgate };
        if (SHOW_BRILLIANT && gatesOk) { special = "brilliant"; reasons.push("brilliant:" + trig); }
      } else if (mateInit) {
        // near-miss (continuation / mate-in-1): record for telemetry, do not badge.
        brilliant = { trigger: "mate_initiation", qualifies: false,
                      mateDistance: mateInit.mateDistance, continuation: mateInit.continuation,
                      needsCoSignal: mateInit.needsCoSignal, gate: bgate };
      }

      // Legendary: the verified piece offer. Independent spectacle path; sits on
      // top of Brilliant when it fires.
      //
      // classify() decides CANDIDACY only. The static gates are the trigger, the
      // obviousness gates, near-best within 0.3, and the non-losing floor. The
      // engine half of the ruleset runs in verify_legendary.py, so promotion needs
      // input.legendaryVerdict:
      //
      //   "pass"          -> verified, badge awarded (top tier)
      //   "fail"          -> rejected, no badge
      //   "inconclusive"  -> verification could not finish inside its budget
      //   absent          -> pending
      //
      // A pending candidate is NOT a Brilliant and is not badged as one: the move
      // keeps whatever grade and special it independently earned, and verification
      // promotes it later or leaves it alone.
      if (offer) {
        var lgStaticOk = gatesOk && cpl <= LEGENDARY_TOLERANCE_CP &&
                         humanAfter >= LEGENDARY_MIN_AFTER_CP;
        var lgVerdict = input.legendaryVerdict || null;
        var lgStatus = !lgStaticOk ? "rejected"
                     : lgVerdict === "pass" ? "verified"
                     : lgVerdict === "fail" ? "rejected"
                     : lgVerdict === "inconclusive" ? "inconclusive"
                     : "pending";
        legendary = {
          trigger: "piece_offer",
          qualifies: lgStatus === "verified",
          status: lgStatus,
          verdict: lgVerdict,
          staticGatesOk: lgStaticOk,
          gate: bgate,
          movedPiece: offer.piece,
          to: offer.to,
          exposureCp: offer.exposureCp,
          // Every legal enemy pawn capture of the destination, with what each one
          // costs the mover against the pre-move baseline. The verifier checks all
          // of them for soundness, so they travel with the candidate.
          pawnCaptures: offer.pawnCaptures,
        };
        if (SHOW_LEGENDARY && lgStatus === "verified") {
          special = "legendary"; reasons.push("legendary:piece_offer");
        }
      }
    }

    // ---- Losing-side prestige floor (Section 2.1) ----
    // Applied LATE, after every eligibility/obviousness gate, so the debug
    // picture still shows the move would otherwise have qualified. A prestige
    // annotation is reserved for moves that leave the player at least roughly
    // level; a uniquely best move that stays clearly worse keeps its objective
    // grade (Miss is not a prestige annotation, so it is never gated here).
    // Escaping a forced mate into a still-losing position lands below the floor
    // and is correctly suppressed with no special mate-escape case needed.
    if (special === "great" || special === "brilliant" || special === "legendary") {
      var opponentMatesAfter = afterMate !== null && afterMate > 0;
      if (opponentMatesAfter) {
        special = null;
        suppressedSpecials.push("great_suppressed_still_mated");
      } else if (humanAfter < PRESTIGE_MIN_AFTER_CP) {
        special = null;
        suppressedSpecials.push(humanAfter < -250 ? "great_suppressed_still_losing"
                                                  : "great_suppressed_still_worse");
      }
    }

    // Reason code for whichever special survived, so every badge is auditable and
    // Part-B detectors slot in without a schema change. Derived AFTER the prestige
    // floor (which can demote special to null).
    var specialReason = null;
    if (special === "miss") specialReason = miss.reason;
    else if (special === "great") specialReason = (drawResource === "unique") ? "unique_draw_resource" : "engine_gap";
    else if (special === "brilliant") specialReason = (brilliant && brilliant.trigger) || "sacrifice";
    else if (special === "legendary") specialReason = "piece_offer";

    // ---- Stage-2 (reconcileGame) inputs: owner-normalized, engine-free --------
    // Convert the raw sign-convention mate distances into "who owns the forced
    // mate" so the post-game reconciler never re-interprets a sign. Mover color is
    // side-to-move in beforeFen (FEN field 2).
    var moverColor = input.beforeFen ? (input.beforeFen.split(" ")[1] === "b" ? "b" : "w") : null;
    var otherColor = moverColor ? (moverColor === "w" ? "b" : "w") : null;
    var mateOwnerBefore = beforeMate === null ? null : (beforeMate > 0 ? moverColor : otherColor);
    var mateOwnerAfter  = afterMate === null ? null : (afterMate < 0 ? moverColor : otherColor);
    // deliversMate (terminal checkmate) was detected up front; credit the mover as the
    // mate owner here (a terminal mate carries no ordinary afterMate score to read).
    if (deliversMate && moverColor) mateOwnerAfter = moverColor;
    var moverEvalAfterCp = humanAfter;   // mover POV; clamped-cache mate fallback
    var greatGapCp = (typeof input.secondBestCp === "number") ? (evalBefore - input.secondBestCp) : null;

    return {
      grade: grade,
      special: special,
      specialReason: specialReason,
      missReason: (special === "miss" ? specialReason : null),  // compat convenience
      // Owner-normalized mate state for reconcileGame() (Stage 2). Stage 2 reads
      // only these, never the raw signed beforeMate/afterMate.
      mateOwnerBefore: mateOwnerBefore,
      mateOwnerAfter: mateOwnerAfter,
      deliversMate: deliversMate,
      moverEvalAfterCp: moverEvalAfterCp,
      greatGapCp: greatGapCp,
      modifiers: modifiers,
      cpl: cpl,
      standing: standing,
      displayGrade: special || grade,
      // Games in the book that played this move here, 0 when it is not book.
      // The count travels with the verdict on purpose: no surface should show
      // a Theory badge without saying how much evidence is behind it.
      book: bookGames || 0,
      flags: {
        forced: modifiers.indexOf("forced") !== -1,
        allowedMate: allowedMate, playedWasTop: playedWasTop,
        winningHeld: winningHeld, losingHeld: losingHeld,
        book: bookGames > 0,
      },
      reasons: reasons,
      suppressedSpecials: suppressedSpecials,
      betterUci: bestUci,
      brilliant: brilliant,   // candidate + evidence, null when no trigger fired
      legendary: legendary,   // candidate + evidence, null when no trigger fired
      // Everything a tuner needs to see WHY this move landed where it did.
      // Callers surface this via window.GRADE_DEBUG.
      debug: {
        evalBefore: evalBefore,
        evalAfter: evalAfter,
        prevEvalCp: (typeof input.prevEvalCp === "number" ? input.prevEvalCp : null),
        secondBestCp: (typeof input.secondBestCp === "number" ? input.secondBestCp : null),
        uniquenessGap: (typeof input.secondBestCp === "number" ? evalBefore - input.secondBestCp : null),
        cpl: cpl,
        legalCount: legalCount,
        drawResource: drawResource,
        beforeMate: beforeMate,   // raw signed distances, debug only
        afterMate: afterMate,
      },
    };
  }

  // ---- shared two-layer verdict formatter (used by live + post-game render) ----
  // Keeps the objective grade visible alongside the special annotation, so a Miss
  // reads e.g. "Blunder. Missed Draw." instead of hiding the grade behind the "✗".
  // One home for the format so live commentary, the review tooltip, and PGN never
  // drift apart.
  function formatMoveVerdict(grade, special, specialReason) {
    function cap(s) { return s ? (s.charAt(0).toUpperCase() + s.slice(1)) : ""; }
    var reasonLabel = specialReason ? (SPECIAL_REASON_LABEL[specialReason] || null) : null;
    if (special === "miss") {
      var gw = cap(grade);
      var ml = reasonLabel || "Missed chance";
      return {
        lead:    (gw ? gw + ". " : "") + ml + ".",                        // "Blunder. Missed Draw."
        compact: (gw ? gw + " " : "") + (SYMBOLS.miss || "✗") + " " + ml, // "Blunder ✗ Missed Draw"
        pgnNote: ml,                                                      // "Missed Draw"
        reasonLabel: reasonLabel,
      };
    }
    if (special && SPECIAL_LEAD[special]) {
      return { lead: SPECIAL_LEAD[special],
               compact: (SYMBOLS[special] || "") + " " + SPECIAL_LEAD[special],
               pgnNote: SPECIAL_LEAD[special], reasonLabel: reasonLabel };
    }
    return { lead: cap(grade), compact: cap(grade), pgnNote: "", reasonLabel: null };
  }

  // ==== Stage 2: post-game game-level reconciliation ==========================
  // reconcileGame(records): a DETERMINISTIC, ENGINE-FREE, IDEMPOTENT pass over a
  // whole game's per-move review records. It MUTATES the records in place (they
  // are the same objects the review UI holds, so the Map/stat/PGN renders pick up
  // the change) and returns them sorted by ply. It only DEMOTES specials that a
  // single-position view over-awards across a cross-ply episode:
  //   1. mate episodes  -> at most one anchor badge for the attacking side;
  //   2. draw episodes   -> no REPEATED unique-draw Great by the same side.
  // Objective grade/cpl are never touched; a Miss is never demoted. Live badges
  // stay provisional (classify()); this is the "considered verdict" for review.
  //
  // Each record is expected to carry (from makeReviewRecord / classify):
  //   moveIndex, fenBefore, uci, grade, provisionalSpecial, provisionalSpecialReason,
  //   special, specialReason, mateOwnerBefore, mateOwnerAfter, deliversMate,
  //   moverEvalAfterCp, drawResource, greatGapCp, brilliant, legendary
  var MATE_CP_FALLBACK = 9000;   // |moverEvalAfterCp| >= this => treat as a mate

  function _isPositiveSpecial(s) { return s === "great" || s === "brilliant" || s === "legendary"; }

  // Side that MOVED on this ply = side-to-move in fenBefore (FEN field 2).
  function _sideOfPly(rec) {
    if (rec && typeof rec.fenBefore === "string") {
      return rec.fenBefore.split(/\s+/)[1] === "b" ? "b" : "w";
    }
    return null;
  }

  // Owner ("w"/"b"/null) of the forced mate AFTER this ply, robust to a server
  // cache that clamped the "mate N" string away (falls back to the mover-POV cp).
  function _ownerAfter(rec) {
    if (!rec) return null;
    if (rec.mateOwnerAfter === "w" || rec.mateOwnerAfter === "b") return rec.mateOwnerAfter;
    if (rec.deliversMate) return _sideOfPly(rec);
    var cp = rec.moverEvalAfterCp, mover = _sideOfPly(rec);
    if (typeof cp === "number" && mover) {
      if (cp >= MATE_CP_FALLBACK) return mover;                       // mover mates
      if (cp <= -MATE_CP_FALLBACK) return mover === "w" ? "b" : "w";  // mover mated
    }
    return null;
  }

  // Repetition key: placement + side + castling + en-passant (ignore clocks).
  function _repetitionKey(fen) {
    if (typeof fen !== "string") return null;
    return fen.split(/\s+/).slice(0, 4).join(" ");
  }

  function _demote(rec, rule, episodeId, anchorMoveIndex) {
    rec.reconciled = {
      fromSpecial: rec.special, fromReason: rec.specialReason, toSpecial: null,
      rule: rule, episodeId: (episodeId == null ? null : episodeId),
      anchorMoveIndex: (anchorMoveIndex == null ? null : anchorMoveIndex),
    };
    rec.special = null;
    rec.specialReason = null;
    rec.displayGrade = rec.grade;
  }

  // Causal anchor score (lexicographic, higher wins): keep the move that CREATED
  // the mate / the sound sacrifice, not the highest icon that appears latest.
  // strength = sacrifice magnitude ONLY (a real brilliance signal). Mate-distance
  // is deliberately NOT used: it would rank a check CLOSER to mate above the move
  // that started the attack, pulling the anchor to the end of a routine mate run.
  // With no sac, equal-tier checks tie on strength and fall to -moveIndex, so the
  // EARLIEST (initiating) forcing move wins.
  function _mateAnchorScore(rec, createsMate) {
    var isSac = !!(rec.brilliant && rec.brilliant.trigger === "sacrifice");
    var tier = rec.special === "legendary" ? 3 : rec.special === "brilliant" ? 2 : 1;
    var strength = (rec.brilliant && typeof rec.brilliant.sacrificeCp === "number") ? rec.brilliant.sacrificeCp : 0;
    return [createsMate ? 1 : 0, isSac ? 1 : 0, tier, strength, -rec.moveIndex];
  }
  function _tupleGt(a, b) {
    for (var i = 0; i < a.length; i++) { if (a[i] !== b[i]) return a[i] > b[i]; }
    return false;
  }

  function reconcileGame(records) {
    if (!records || !records.length) return records || [];

    // Step 0: reset each record to its provisional (Stage-1) verdict so the pass
    // is idempotent and safe to re-run after a re-analysis.
    for (var s = 0; s < records.length; s++) {
      var rec0 = records[s];
      if (Object.prototype.hasOwnProperty.call(rec0, "provisionalSpecial")) {
        rec0.special = rec0.provisionalSpecial;
        rec0.specialReason = (rec0.provisionalSpecialReason != null) ? rec0.provisionalSpecialReason : null;
      }
      rec0.displayGrade = rec0.special || rec0.grade;
      rec0.reconciled = null;
    }

    records = records.slice().sort(function (a, b) { return a.moveIndex - b.moveIndex; });

    var episodeSeq = 0;

    // ---- Pass 1: mate episodes (state machine on the mate owner AFTER each ply) -
    var owner = null, epId = null, candidates = [], prevIndex = null;

    function closeMateEpisode() {
      if (candidates.length > 1) {
        var best = candidates[0].rec, bestScore = candidates[0].score;
        for (var k = 1; k < candidates.length; k++) {
          if (_tupleGt(candidates[k].score, bestScore)) { best = candidates[k].rec; bestScore = candidates[k].score; }
        }
        for (var m = 0; m < candidates.length; m++) {
          if (candidates[m].rec !== best) _demote(candidates[m].rec, "mate_episode_dedup", epId, best.moveIndex);
        }
      }
      owner = null; epId = null; candidates = [];
    }
    function startMateEpisode(rec, ownerAfter, mover) {
      owner = ownerAfter; episodeSeq += 1; epId = episodeSeq; candidates = [];
      if (mover === owner && _isPositiveSpecial(rec.special)) {
        candidates.push({ rec: rec, score: _mateAnchorScore(rec, true) });
      }
      if (rec.deliversMate) closeMateEpisode();
    }

    for (var i = 0; i < records.length; i++) {
      var rec = records[i];
      if (prevIndex !== null && rec.moveIndex !== prevIndex + 1) closeMateEpisode();  // gap -> fail closed
      prevIndex = rec.moveIndex;

      var mover = _sideOfPly(rec);
      var ownerAfter = _ownerAfter(rec);

      if (owner === null) {
        if (ownerAfter !== null) startMateEpisode(rec, ownerAfter, mover);            // null -> X : new episode
      } else if (ownerAfter === owner && !rec.deliversMate) {
        if (mover === owner && _isPositiveSpecial(rec.special)) {                     // episode continues
          candidates.push({ rec: rec, score: _mateAnchorScore(rec, false) });
        }
      } else if (ownerAfter === owner && rec.deliversMate) {
        if (mover === owner && _isPositiveSpecial(rec.special)) {                     // mate delivered
          candidates.push({ rec: rec, score: _mateAnchorScore(rec, false) });
        }
        closeMateEpisode();
      } else {
        closeMateEpisode();                                                           // owner -> null / flipped
        if (ownerAfter !== null) startMateEpisode(rec, ownerAfter, mover);            // may re-create at once
      }
    }
    closeMateEpisode();

    // ---- Pass 2: repetition-aware draw suppression (per side) ------------------
    // A draw episode = consecutive plies with drawResource in {unique, non_unique}.
    // unknown / not_draw / a moveIndex gap close it immediately (no v1 debounce).
    // Only an ALREADY-AWARDED unique-draw Great's position/move is remembered, so
    // the FIRST hold always survives and two DISTINCT saves both survive; a later
    // Great that repeats an awarded position or hold-move (fortress shuffle) is cut.
    var seenPos = { w: {}, b: {} }, seenMove = { w: {}, b: {} };
    function resetDraw() { seenPos = { w: {}, b: {} }; seenMove = { w: {}, b: {} }; }
    prevIndex = null;

    for (var j = 0; j < records.length; j++) {
      var d = records[j];
      if (prevIndex !== null && d.moveIndex !== prevIndex + 1) resetDraw();
      prevIndex = d.moveIndex;

      var drawLike = d.drawResource === "unique" || d.drawResource === "non_unique";
      if (!drawLike) { resetDraw(); continue; }

      if (d.special === "great" && d.specialReason === "unique_draw_resource") {
        var side = _sideOfPly(d), key = _repetitionKey(d.fenBefore), uci = d.uci;
        if (side) {
          var repeated = (key && seenPos[side][key]) || (uci && seenMove[side][uci]);
          if (repeated) {
            _demote(d, "draw_repetition", null, null);
          } else {
            if (key) seenPos[side][key] = true;
            if (uci) seenMove[side][uci] = true;
          }
        }
      }
    }

    return records;
  }

  var MoveGrader = {
    classify: classify,
    reconcileGame: reconcileGame,
    scoreToCp: scoreToCp,
    formatMoveVerdict: formatMoveVerdict,
    SYMBOLS: SYMBOLS,
    COLORS: COLORS,
    QUALITY_LEAD: QUALITY_LEAD,
    STANDING_TAIL: STANDING_TAIL,
    SPECIAL_LEAD: SPECIAL_LEAD,
    SPECIAL_REASON_LABEL: SPECIAL_REASON_LABEL,
    PRESTIGE_MIN_AFTER_CP: PRESTIGE_MIN_AFTER_CP,
    // The Legendary static gates, exported so the verifier and the fixture tests
    // read the shipped numbers instead of copying them. The engine-side numbers
    // (window plies, verification depth) live in verify_legendary.py; no parameter
    // of the ruleset is written down twice.
    LEGENDARY_TOLERANCE_CP: LEGENDARY_TOLERANCE_CP,
    LEGENDARY_MIN_AFTER_CP: LEGENDARY_MIN_AFTER_CP,
    LEGENDARY_MIN_EXPOSURE_CP: LEGENDARY_MIN_EXPOSURE_CP,
  };

  if (typeof window !== "undefined") window.MoveGrader = MoveGrader;
  if (typeof module !== "undefined" && module.exports) module.exports = MoveGrader;
})();
