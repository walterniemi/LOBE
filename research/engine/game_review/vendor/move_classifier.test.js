// Fixture tests for move_classifier.js — run with: node static/js/move_classifier.test.js
// Proves the objective grade ladder, the Miss detector, and the Great
// obviousness gate (the Ne4/Bd7 false-positive guards), plus live/post-game
// parity: one classify() call, same result whoever the caller is.

global.Chess = require("./chess.min.js").Chess;
var MG = require("./move_classifier.js");

var pass = 0, fail = 0;
function check(name, cond, extra) {
  if (cond) { pass++; }
  else { fail++; console.error("FAIL: " + name + (extra ? "  " + JSON.stringify(extra) : "")); }
}
function eq(name, got, want) { check(name + " (got " + JSON.stringify(got) + ")", got === want); }

// ---- objective grade ladder ------------------------------------------------
eq("top move -> best",
   MG.classify({ evalBefore: 30, evalAfter: -30, bestUci: "e2e4", playedUci: "e2e4" }).grade, "best");
eq("cpl 20 -> excellent",
   MG.classify({ evalBefore: 30, evalAfter: -10, bestUci: "e2e4", playedUci: "d2d4" }).grade, "excellent");
eq("cpl 35 -> good",
   MG.classify({ evalBefore: 30, evalAfter: 5, bestUci: "e2e4", playedUci: "d2d4" }).grade, "good");
eq("cpl 60 -> inaccuracy",
   MG.classify({ evalBefore: 30, evalAfter: 30, bestUci: "e2e4", playedUci: "d2d4" }).grade, "inaccuracy");
eq("cpl 150 -> mistake",
   MG.classify({ evalBefore: 30, evalAfter: 120, bestUci: "e2e4", playedUci: "d2d4" }).grade, "mistake");
eq("cpl 400 -> blunder",
   MG.classify({ evalBefore: 30, evalAfter: 400, bestUci: "e2e4", playedUci: "d2d4" }).grade, "blunder");

// winning-side dampening vs losing-side honesty
eq("+700 -> +500 held -> good (not mistake)",
   MG.classify({ evalBefore: 700, evalAfter: -500, bestUci: "a", playedUci: "b" }).grade, "good");
eq("-700 -> -3000 losing -> mistake (not good)",
   MG.classify({ evalBefore: -700, evalAfter: 3000, bestUci: "a", playedUci: "b" }).grade, "mistake");

// mate override
eq("allowed forced mate -> blunder",
   MG.classify({ evalBefore: 50, evalAfter: -50, evalBeforeStr: "cp 50", evalAfterStr: "mate 2",
                 bestUci: "a", playedUci: "b" }).grade, "blunder");

// ---- stale-eval self-guard -------------------------------------------------
var stale = MG.classify({ evalBefore: 30, evalAfter: -30, bestUci: "e2e4", playedUci: "e2e4",
                          beforeFen: new Chess().fen(),
                          afterFen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b KQkq - 0 1" });
check("stale FEN -> no classification", stale.grade === null && stale.reasons.indexOf("stale_eval") !== -1, stale);
var aligned = MG.classify({ evalBefore: 30, evalAfter: -30, bestUci: "e2e4", playedUci: "e2e4",
                            beforeFen: new Chess().fen(),
                            afterFen: "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1" });
eq("aligned FENs -> classifies (best)", aligned.grade, "best");

// ---- Miss ------------------------------------------------------------------
var miss = MG.classify({ evalBefore: 200, evalAfter: 50, prevEvalCp: 50,
                         bestUci: "g1f3", playedUci: "a2a3" });
eq("opponent gift squandered back to level -> Miss", miss.special, "miss");
eq("  ...underlying grade still objective (mistake)", miss.grade, "mistake");

eq("+700 -> +500 while winning -> NOT Miss",
   MG.classify({ evalBefore: 700, evalAfter: -500, prevEvalCp: 400, bestUci: "a", playedUci: "b" }).special, null);
eq("no edge to squander (evalBefore < 80) -> NOT Miss",
   MG.classify({ evalBefore: 40, evalAfter: 40, prevEvalCp: 300, bestUci: "a", playedUci: "b" }).special, null);
eq("played the top move -> NOT Miss",
   MG.classify({ evalBefore: 200, evalAfter: 50, prevEvalCp: 50, bestUci: "a1a1", playedUci: "a1a1" }).special, null);
var missedMate = MG.classify({ evalBefore: 10000, evalAfter: 100,
   evalBeforeStr: "mate 2", evalAfterStr: "cp 100", bestUci: "a1a8", playedUci: "b1b2" });
eq("had forced mate, threw it away -> Miss", missedMate.special, "miss");
// A move that DELIVERS checkmate is never a Miss, even when the engine's chosen
// mate-in-1 is a different move (playedWasTop false). Two rooks, two back-rank mates:
// play Re8# while the engine picked Rd8#. A terminal mate yields afterMate 0, which the
// old check mistook for a dropped mate; deliversMate (from afterFen) now guards it.
var MATE_BEFORE = "6k1/5ppp/8/8/8/8/5PPP/3RR1K1 w - - 0 1";
var MATE_AFTER  = "4R1k1/5ppp/8/8/8/8/5PPP/3R2K1 b - - 1 1";
var deliveredMate = MG.classify({ evalBefore: 100000, evalAfter: -100000,
   evalBeforeStr: "mate 1", evalAfterStr: "mate 0", secondBestCp: 100000,
   bestUci: "d1d8", playedUci: "e1e8", beforeFen: MATE_BEFORE, afterFen: MATE_AFTER });
eq("checkmating move (not the engine's chosen mate) is NOT a Miss", deliveredMate.special, null);

// ---- Great obviousness gate ------------------------------------------------
var NON_OBVIOUS = "4k3/8/8/8/8/2N5/8/4K3 w - - 0 1";        // Nc3 free, quiet Ne4
var ATTACKED    = "4k3/8/8/8/1p6/2N5/8/4K3 w - - 0 1";      // pawn b4 attacks Nc3 (Ne4 = obvious save)
var RECAP       = "4k3/8/8/8/4p3/8/4R3/4K3 w - - 0 1";      // Rxe4 recapture

function greatInput(fen, played, secondBest, extra) {
  var inp = { evalBefore: 120, evalAfter: -120, secondBestCp: secondBest,
              bestUci: played, playedUci: played, beforeFen: fen };
  if (extra) for (var k in extra) inp[k] = extra[k];
  return inp;
}

var great = MG.classify(greatInput(NON_OBVIOUS, "c3e4", 0));
eq("unique + quiet + non-obvious -> Great", great.special, "great");

// playedWasTop already guarantees the #1 move, so a noisy high cpl (eval wobble
// between the before-ply and after-ply searches, common in sharp/won-endgame
// positions) must NOT block Great. Locks in the removal of the cpl gate.
var noisyCpl = MG.classify(greatInput(NON_OBVIOUS, "c3e4", 0, { evalAfter: 60 }));
eq("unique + playedWasTop + noisy high cpl -> still Great", noisyCpl.special, "great");

var obvious = MG.classify(greatInput(ATTACKED, "c3e4", 0));
eq("Ne4 obvious attacked-piece save -> NOT Great", obvious.special, null);
check("  ...suppression recorded", obvious.suppressedSpecials.indexOf("great_suppressed_obvious_save") !== -1, obvious.suppressedSpecials);

// Bd7 trap (real position): Black is in check from Qc6, and the c8 bishop it
// moves is itself attacked. There is NO in-check gate; Bd7 is caught by the
// attacked-piece-save gate (hanging piece saves itself, quietly). -> NOT Great.
var BD7 = "r1bqk2r/p3bppp/2Q2n2/4p1N1/8/8/PPPP1PPP/RNB1K2R b KQkq - 0 8";
var bd7 = MG.classify(greatInput(BD7, "c8d7", 0));
eq("Bd7 (attacked bishop saves itself while blocking check) -> NOT Great", bd7.special, null);
check("  ...suppressed as attacked-piece save (not in-check)",
      bd7.suppressedSpecials.indexOf("great_suppressed_obvious_save") !== -1, bd7.suppressedSpecials);

// Kf1 (real king-hunt position): the king is in check and threads to the one
// safe square that holds the win. A king is excluded from the attacked-save
// gate, and there is no in-check gate -> a king escape stays Great-eligible.
var KF1 = "4q1k1/1pp2rp1/1n4RP/3pPpQ1/1p3B2/2P1P3/r3KP2/8 w - - 3 31";
var kf1 = MG.classify(greatInput(KF1, "e2f1", 0));
eq("Kf1 (king escapes check to the one winning square) -> Great", kf1.special, "great");
// Kf1 also confirms the near-forced guard is exempt when the king can move.

// Near-forced guard (real production false positive): after Rxe5+ Black has only
// TWO legal moves (Be7, Qe7) and the king is boxed in. Qe7 hangs the queen to
// Rxe7+, so Be7's big gap is spurious and the move is obvious. < 4 legal moves
// AND no king move -> NOT Great.
var BE7 = "r1bqkb1r/pppp1ppp/3n4/1B2R3/8/8/PPPP1PPP/RNBQ2K1 b kq - 0 7";
var be7 = MG.classify(greatInput(BE7, "f8e7", -400));
eq("Be7 (2 legal moves, king boxed in) -> NOT Great", be7.special, null);
check("  ...suppressed near_forced",
      be7.suppressedSpecials.indexOf("great_suppressed_near_forced") !== -1, be7.suppressedSpecials);

// Interposition by an UN-attacked piece (Qb5+ forks king/Ra6/Na4). Two rooks can
// block on c6; only the c8 rook works, because the a6 rook is tied to defending
// the a4 knight. Blocking with the unattacked c8 rook is a find -> Great; blocking
// with the attacked a6 rook trips the attacked-save gate (and also loses).
var FORK = "2rqkb2/5ppp/r3p3/1Q6/n3P3/8/PPPP1PPP/RN2K2R b KQ - 0 1";
var rcc6 = MG.classify({ evalBefore: 128, evalAfter: -128, secondBestCp: -304,
                         bestUci: "c8c6", playedUci: "c8c6", beforeFen: FORK });
eq("Rcc6 (unattacked rook interposes, right one of two) -> Great", rcc6.special, "great");
var rac6 = MG.classify({ evalBefore: 128, evalAfter: -128, secondBestCp: -304,
                         bestUci: "a6c6", playedUci: "a6c6", beforeFen: FORK });
eq("Rac6 (attacked rook interposes) -> NOT Great", rac6.special, null);
check("  ...suppressed as attacked-piece save",
      rac6.suppressedSpecials.indexOf("great_suppressed_obvious_save") !== -1, rac6.suppressedSpecials);

// ---- Losing-side prestige floor (Section 2.1) ------------------------------
// Prestige requires humanAfter >= -80 AND no forced mate remaining. Applied
// after every other gate; annotation only. NON_OBVIOUS is a quiet non-attacked
// move so ONLY the floor varies. humanAfter = -evalAfter.
function floorInput(evalBefore, evalAfter, secondBest, extra) {
  var e = { evalBefore: evalBefore, evalAfter: evalAfter };
  if (extra) for (var k in extra) e[k] = extra[k];
  return greatInput(NON_OBVIOUS, "c3e4", secondBest, e);
}
// Draw-resource signal (replaces the brittle exact-0 veto). A UNIQUE draw (the
// best move holds while the runner-up loses) IS a defensive find -> Great; a
// non-unique or unconfirmable drawn position is not. Near-equal LIVE defenses
// (off the draw band) still qualify via the normal path (-50 / -80 rows below).
var uniqueDraw = MG.classify(floorInput(0, 0, -200));
eq("unique draw (0, 2nd -200) -> Great", uniqueDraw.special, "great");
eq("  ...reason unique_draw_resource", uniqueDraw.specialReason, "unique_draw_resource");
var staleDraw = MG.classify(floorInput(0, 0, -20));
eq("non-unique draw (0, 2nd -20) -> NOT Great", staleDraw.special, null);
check("  ...suppressed non_unique_draw",
      staleDraw.suppressedSpecials.indexOf("great_suppressed_non_unique_draw") !== -1, staleDraw.suppressedSpecials);
var hystDraw = MG.classify(floorInput(0, 0, -130));
eq("draw with runner-up in the hysteresis gap (2nd -130) -> NOT Great", hystDraw.special, null);
check("  ...suppressed draw_unknown",
      hystDraw.suppressedSpecials.indexOf("great_suppressed_draw_unknown") !== -1, hystDraw.suppressedSpecials);
eq("live near-equal defense (after -20) -> Great",
   MG.classify(floorInput(-20, 20, -200)).special, "great");
eq("defense leaves -50 -> Great",
   MG.classify(floorInput(-50, 50, -200)).special, "great");
eq("defense leaves -80 (boundary) -> Great",
   MG.classify(floorInput(-80, 80, -200)).special, "great");
var worse = MG.classify(floorInput(-81, 81, -250));
eq("defense leaves -81 -> NOT Great", worse.special, null);
check("  ...suppressed still_worse",
      worse.suppressedSpecials.indexOf("great_suppressed_still_worse") !== -1, worse.suppressedSpecials);
var losing = MG.classify(floorInput(-300, 300, -500));
eq("defense leaves -300 -> NOT Great", losing.special, null);
check("  ...suppressed still_losing",
      losing.suppressedSpecials.indexOf("great_suppressed_still_losing") !== -1, losing.suppressedSpecials);
var stillMated = MG.classify(floorInput(-100, 100, -200, { evalBeforeStr: "mate -3", evalAfterStr: "mate 8" }));
eq("mate-in-3 becomes mate-in-8 -> NOT Great", stillMated.special, null);
check("  ...suppressed still_mated",
      stillMated.suppressedSpecials.indexOf("great_suppressed_still_mated") !== -1, stillMated.suppressedSpecials);
// Escaping a forced mate INTO a dead draw is correct defense, not a Great (the
// dead-draw rule catches it: evalBefore 0). Escaping mate into a LIVE position
// would still qualify; only the flat-0.00 outcome is excluded.
var escapedToDraw = MG.classify(floorInput(0, 0, -200, { evalBeforeStr: "mate -2", evalAfterStr: "cp 0" }));
eq("forced mate escaped into a draw (mate-valued before) -> NOT Great", escapedToDraw.special, null);
check("  ...suppressed draw_unknown (mate-valued eval, uniqueness unconfirmable)",
      escapedToDraw.suppressedSpecials.indexOf("great_suppressed_draw_unknown") !== -1, escapedToDraw.suppressedSpecials);
var escapedLosing = MG.classify(floorInput(-300, 300, -500, { evalBeforeStr: "mate -2", evalAfterStr: "cp 300" }));
eq("forced mate escaped but still -3 -> NOT Great", escapedLosing.special, null);
check("  ...suppressed still_losing",
      escapedLosing.suppressedSpecials.indexOf("great_suppressed_still_losing") !== -1, escapedLosing.suppressedSpecials);
// Guard: the canonical defensive Great (Kf8, real humanAfter -8) stays Great.
eq("Kf8 real standing (-8) is above the floor -> Great",
   MG.classify(greatInput("r1b3k1/ppppbp1p/8/6p1/3P4/2P5/PP1N1PPP/4RBK1 b - - 0 1", "g8f8", -205,
                          { evalBefore: -2, evalAfter: 8 })).special, "great");

var recap = MG.classify(greatInput(RECAP, "e2e4", 0, { prevMoveUci: "d5e4", prevMoveWasCapture: true }));
eq("recapture -> NOT Great", recap.special, null);
check("  ...suppression recorded", recap.suppressedSpecials.indexOf("great_suppressed_recapture") !== -1, recap.suppressedSpecials);

// Free-material grab (Bxa4 family): quiet capture with no recapture -> NOT Great.
var FREE_GRAB = "7k/8/8/8/p7/8/2B5/4K3 w - - 0 1";        // Bxa4, pawn undefended, no recapture
var grab = MG.classify(greatInput(FREE_GRAB, "c2a4", 0));
eq("free-material capture (no recapture) -> NOT Great", grab.special, null);
check("  ...suppression recorded", grab.suppressedSpecials.indexOf("great_suppressed_free_material") !== -1, grab.suppressedSpecials);

// Capture INTO a defended square (trade/tension) -> Great still allowed (the
// French-timing / which-piece-recaptures case must survive the gate).
var TENSION = "4k3/8/2p5/3p4/8/8/8/3RK3 w - - 0 1";      // Rxd5, defended by c6 pawn -> recapture exists
var tension = MG.classify(greatInput(TENSION, "d1d5", 0));
eq("capture into defended square (recapture exists) -> Great NOT suppressed by material gate",
   tension.suppressedSpecials.indexOf("great_suppressed_free_material"), -1);

// Already-winning = cleanup: if the SECOND-best move also keeps you winning,
// finding the best move wasn't decisive -> NOT Great (the Nxd4 case).
var cleanup = MG.classify({ evalBefore: 574, evalAfter: -574, secondBestCp: 254,
  bestUci: "c3e4", playedUci: "c3e4", beforeFen: NON_OBVIOUS });
eq("2nd-best still winning (cleanup) -> NOT Great", cleanup.special, null);
check("  ...suppressed as already-winning",
  cleanup.suppressedSpecials.indexOf("great_suppressed_already_winning") !== -1, cleanup.suppressedSpecials);
// Precise only-move: the position is winning ONLY via this move (2nd-best loses),
// so it stays Great even though the best eval is high (the Nf6 / Rd1+ case).
var save = MG.classify({ evalBefore: 574, evalAfter: -574, secondBestCp: -227,
  bestUci: "c3e4", playedUci: "c3e4", beforeFen: NON_OBVIOUS });
eq("2nd-best losing (precise save, high best eval) -> Great", save.special, "great");

var tinyGap = MG.classify(greatInput(NON_OBVIOUS, "c3e4", 115));  // gap 5
eq("unique-but-tiny-gap (2nd best 5cp) -> NOT Great (Best)", tinyGap.special, null);
eq("  ...still objectively Best", tinyGap.grade, "best");

var noSecond = MG.classify({ evalBefore: 120, evalAfter: -120, bestUci: "c3e4", playedUci: "c3e4",
                             beforeFen: NON_OBVIOUS });  // secondBestCp missing
eq("missing secondBestCp -> fail closed, NOT Great", noSecond.special, null);
check("  ...suppression recorded", noSecond.suppressedSpecials.indexOf("great_suppressed_missing_second_best") !== -1, noSecond.suppressedSpecials);

// ---- forced (modifier, never great) ---------------------------------------
var FORCED = "8/8/8/8/8/3k4/1q6/K7 w - - 0 1";  // only legal move: Kxb2
check("only-legal-move sanity (chess.js sees 1 move)", new Chess(FORCED).moves().length === 1);
var forced = MG.classify(greatInput(FORCED, "a1b2", 0));
check("forced -> modifiers:[forced]", forced.modifiers.indexOf("forced") !== -1, forced.modifiers);
eq("forced -> never Great", forced.special, null);

// ---- real calibration positions from game3 (user-confirmed verdicts) -------
// 17...Kf8: the 7 obvious bishop retreats all lose 2+ pawns; the quiet king move
// is the unique hold -> a genuine Great DEFENSIVE find. Must stay Great.
var KF8 = MG.classify({ evalBefore: -7, evalAfter: -3, evalBeforeStr: "cp -7", evalAfterStr: "cp -3",
  secondBestCp: -300, bestUci: "g8f8", playedUci: "g8f8",
  beforeFen: "r1b3k1/ppppbp1p/8/6p1/3P4/2P5/PP1N1PPP/4RBK1 b - - 3 17" });
eq("game3 17...Kf8 -> Great (hard defensive hold, KEEP)", KF8.special, "great");
// 26...Bxa4: grabs an undefended pawn (no recapture) -> obvious free material.
var BXA4 = MG.classify({ evalBefore: 186, evalAfter: -195, evalBeforeStr: "cp 186", evalAfterStr: "cp -195",
  secondBestCp: 80, bestUci: "d7a4", playedUci: "d7a4",
  beforeFen: "r4k2/3bbp2/1p6/p1pp2p1/P2P3p/2PB1N2/1P3PPP/4R1K1 b - - 1 26" });
eq("game3 26...Bxa4 -> NOT Great (free material)", BXA4.special, null);
check("  ...suppressed as free material",
  BXA4.suppressedSpecials.indexOf("great_suppressed_free_material") !== -1, BXA4.suppressedSpecials);

// ---- parity: one grader, same result for either caller ---------------------
// A "live" caller and a "post-game" caller carrying identical underlying
// numbers must land on the same objective grade — the actual bug being fixed.
var liveShaped = { evalBefore: 30, evalAfter: 120, bestUci: "e2e4", playedUci: "g1f3",
                   beforeFen: new Chess().fen() };
var postShaped = { evalBefore: 30, evalAfter: 120, bestUci: "e2e4", playedUci: "g1f3",
                   secondBestCp: -10, prevEvalCp: 25 };
eq("parity: live vs post-game same grade",
   MG.classify(liveShaped).grade, MG.classify(postShaped).grade);

// ---- Brilliant: mate-initiation (SHADOW; computed, never badged yet) --------
// A move that CREATES a forced mate (afterMate < 0) from a non-mate position
// (no prior mate) qualifies. In shadow mode it is attached to `.brilliant` but
// `special` is unchanged (stays Great here).
var miQual = MG.classify({ evalBefore: 300, evalAfter: -99995, secondBestCp: 50,
  evalBeforeStr: "cp 300", evalAfterStr: "mate -5",
  bestUci: "c3e4", playedUci: "c3e4", beforeFen: NON_OBVIOUS });
check("mate-initiation -> brilliant candidate qualifies", !!(miQual.brilliant && miQual.brilliant.qualifies), miQual.brilliant);
eq("  ...and IS badged brilliant (live)", miQual.special, "brilliant");
// Continuation: a mate already existed before the move -> not a NEW brilliancy.
var miCont = MG.classify({ evalBefore: 99990, evalAfter: -99995, secondBestCp: 50,
  evalBeforeStr: "mate 4", evalAfterStr: "mate -3",
  bestUci: "c3e4", playedUci: "c3e4", beforeFen: NON_OBVIOUS });
eq("mate continuation -> NOT a brilliant candidate", miCont.brilliant.qualifies, false);
check("  ...flagged continuation", miCont.brilliant.continuation === true, miCont.brilliant);
// Created mate-in-1: needs a co-signal (not built) -> does not qualify alone.
var miOne = MG.classify({ evalBefore: 300, evalAfter: -99999, secondBestCp: 50,
  evalBeforeStr: "cp 300", evalAfterStr: "mate -1",
  bestUci: "c3e4", playedUci: "c3e4", beforeFen: NON_OBVIOUS });
eq("created mate-in-1 alone -> NOT a candidate (needs co-signal)", miOne.brilliant.qualifies, false);
check("  ...flagged needsCoSignal", miOne.brilliant.needsCoSignal === true, miOne.brilliant);
// A recapture that happens to mate -> gated (Brilliant runs behind the gates).
var miRecap = MG.classify({ evalBefore: 300, evalAfter: -99995, secondBestCp: 50,
  evalBeforeStr: "cp 300", evalAfterStr: "mate -5",
  bestUci: "e2e4", playedUci: "e2e4", beforeFen: RECAP,
  prevMoveUci: "d5e4", prevMoveWasCapture: true });
eq("recapture that mates -> NOT a candidate (obviousness gate)", miRecap.brilliant.qualifies, false);
check("  ...gate = recapture", miRecap.brilliant.gate === "recapture", miRecap.brilliant);
// A move that creates no mate and offers nothing -> no brilliant object.
eq("no mate created -> brilliant is null",
   MG.classify(greatInput(NON_OBVIOUS, "c3e4", 0)).brilliant, null);

// ---- Brilliant: sacrifice (client-side lite SEE) ----------------------------
// Bxh7+ (the Greek gift): the bishop moves to h7 where the king can take it, a
// near-best minor sacrifice -> Brilliant. FEN has Black king g8, pawn h7.
var GREEK = "6k1/5ppp/8/8/8/3B4/8/6K1 w - - 0 1";           // Bd3, Black Kg8 + h7 pawn
var greek = MG.classify({ evalBefore: 40, evalAfter: -40, secondBestCp: 20,
  evalBeforeStr: "cp 40", evalAfterStr: "cp -40",
  bestUci: "d3h7", playedUci: "d3h7", beforeFen: GREEK });   // Bxh7+ (Kxh7 available)
// (synthetic evals; the point is the sacrifice trigger + gates, not the exact cp)
check("Bxh7+ offers a minor piece the king can take -> sacrifice detected",
      greek.brilliant && greek.brilliant.trigger === "sacrifice" && greek.brilliant.sacrificeCp >= 200,
      greek.brilliant);
// A quiet best move that offers nothing is not a sacrifice.
eq("quiet non-offering move -> no sacrifice trigger",
   MG.classify(greatInput(NON_OBVIOUS, "c3e4", 0)).brilliant, null);
// Even trade is NOT a sacrifice (real production false positive): 7...Nxe5 takes
// a knight and is recaptured by Rxe5, net material zero. The offered value must
// be net of what the move captured.
var TRADE = "r1bqk2r/ppppbppp/2nn4/4N3/8/8/PPPP1PPP/RNBQRBK1 b kq - 2 7";
eq("Nxe5 even knight trade -> NOT a sacrifice (no brilliant)",
   MG.classify({ evalBefore: 23, evalAfter: -31, secondBestCp: 10,
     bestUci: "c6e5", playedUci: "c6e5", beforeFen: TRADE }).brilliant, null);

// ---- Legendary: the verified piece offer (overhauled 2026-09-27) --------------
// 1...Qg3, the real "gold coins" move: queen to g3, no capture, no check, where the
// f2 AND h2 pawns can both legally take it. Played from a winning position (cleanup
// waived). The queen left c3 where the Rc5 attacked it, so the attacked-save gate
// must be waived: it is being offered, not saved.
var QG3 = "5rk1/pp4pp/4p3/2R3Q1/3n4/2q4r/P1P2PPP/5RK1 b - - 0 1";
function qg3At(verdict) {
  var inp = { evalBefore: 490, evalAfter: -480, secondBestCp: 490,
    evalBeforeStr: "cp 490", evalAfterStr: "cp -480",
    bestUci: "c3g3", playedUci: "c3g3", beforeFen: QG3 };
  if (verdict) inp.legendaryVerdict = verdict;
  return MG.classify(inp);
}
var qg3 = qg3At(null);
check("Qg3 -> legendary candidate, every static gate passes",
      qg3.legendary && qg3.legendary.staticGatesOk, qg3.legendary);
eq("  trigger is the piece offer", qg3.legendary.trigger, "piece_offer");
// Exposure is measured against the balance BEFORE the move: the queen (900) less
// the pawn a recapture on g3 wins back (100). Both pawn captures cost the same.
eq("  exposure = 800cp against the pre-move baseline", qg3.legendary.exposureCp, 800);
eq("  both the f2 and h2 captures are recorded for the verifier",
   qg3.legendary.pawnCaptures.length, 2);
// An UNVERIFIED candidate is not badged, and is not quietly shown as Brilliant on
// the strength of being a Legendary candidate: the move keeps whatever it earned on
// its own merits (here a sacrifice Brilliant) until the verifier speaks.
eq("  status pending with no verdict", qg3.legendary.status, "pending");
check("  ...and is NOT badged legendary while pending", qg3.special !== "legendary", qg3.special);

var qg3ok = qg3At("pass");
eq("Qg3 + verdict pass -> badged legendary (top tier, overrides brilliant)",
   qg3ok.special, "legendary");
eq("  reason code", qg3ok.specialReason, "piece_offer");
eq("Qg3 + verdict fail -> no legendary badge",
   qg3At("fail").special === "legendary", false);
eq("Qg3 + verdict inconclusive -> no badge, status preserved",
   qg3At("inconclusive").legendary.status, "inconclusive");

// Near-best is 0.3 now. The shipped rule allowed a full pawn (100cp), so this gate
// TIGHTENED: the same position with a move costing half a pawn is rejected at the
// static gate even when the verifier passes it.
var qg3Loose = MG.classify({ evalBefore: 490, evalAfter: -440, secondBestCp: 490,
  evalBeforeStr: "cp 490", evalAfterStr: "cp -440",
  bestUci: "c3g3", playedUci: "c3g3", beforeFen: QG3, legendaryVerdict: "pass" });
eq("cpl 50 -> outside the 0.3 near-best gate -> rejected",
   qg3Loose.legendary.status, "rejected");
check("  ...and not badged legendary", qg3Loose.special !== "legendary", qg3Loose.special);

// ---- Legendary from WHITE's side (colour-symmetry regression guard) ----------
// Qg6 is the exact colour mirror of Qg3: the queen lands where the f7 and h7
// pawns attack it, no capture, near-best. This once returned brilliant, not
// legendary, because the trigger read `c.turn` (the function reference) instead
// of `c.turn()`, leaving moverWhite permanently false so White never fired. The
// overhauled trigger derives nothing from the mover's colour, which is why that
// class of bug cannot come back, but both colours are still asserted.
var QG6 = "5rk1/p1p2ppp/2Q4R/3N4/2r3q1/4P3/PP4PP/5RK1 w - - 0 1";
var qg6 = MG.classify({ evalBefore: 490, evalAfter: -480, secondBestCp: 490,
  evalBeforeStr: "cp 490", evalAfterStr: "cp -480",
  bestUci: "c6g6", playedUci: "c6g6", beforeFen: QG6, legendaryVerdict: "pass" });
eq("Qg6 (White) -> badged legendary (colour symmetry with Qg3)",
   qg6.special, "legendary");
eq("  ...same 800cp exposure as its mirror", qg6.legendary.exposureCp, 800);

// ---- Outpost Brilliant: positional raw-geometry rule (2026-08) ---------------
// A knight to the opponent's 6th rank, or a minor to the 7th, non-capture and
// best-or-near-best, fires Brilliant tagged as an outpost. cpl = evalBefore + evalAfter.
// Karpov-Kasparov 1985 G16, 16...Nd3, the "octopus": knight to Black's 6th rank (d3).
var OCTOPUS = "r2qr1k1/5ppp/p4n2/1pbP1bB1/1n6/N1N2B2/PP1Q1PPP/3R1RK1 b - - 0 16";
var nd3 = MG.classify({ evalBefore: 47, evalAfter: -45, secondBestCp: 43,
  evalBeforeStr: "cp 47", evalAfterStr: "cp -45",
  bestUci: "b4d3", playedUci: "b4d3", beforeFen: OCTOPUS });
eq("Nd3 octopus -> Brilliant", nd3.special, "brilliant");
eq("  ...tagged outpost_knight", nd3.specialReason, "outpost_knight");
// Karpov-Unzicker 1974, 24.Ba7: minor piece to White's 7th rank (a7).
var BA7 = "r1rq1bk1/1n1b1p1p/3p1np1/1p1Pp3/1Pp1P3/2P1BNNP/R2Q1PP1/1B2R1K1 w - - 0 24";
var ba7 = MG.classify({ evalBefore: 90, evalAfter: -88, secondBestCp: 52,
  evalBeforeStr: "cp 90", evalAfterStr: "cp -88",
  bestUci: "e3a7", playedUci: "e3a7", beforeFen: BA7 });
eq("Ba7 restriction -> Brilliant", ba7.special, "brilliant");
eq("  ...tagged outpost_minor", ba7.specialReason, "outpost_minor");
// Guard the near-best gate: a knight to the 6th that is 0.32 off best does NOT fire.
var nd3Loss = MG.classify({ evalBefore: 47, evalAfter: -15, secondBestCp: 43,
  bestUci: "f6e4", playedUci: "b4d3", beforeFen: OCTOPUS });
eq("knight to 6th but >0.2 off best -> NOT outpost", nd3Loss.special, null);
// A pawn-SUPPORTED knight to the 6th (here in front of the d7 rook) is a routine
// protected outpost, NOT a Brilliant: the pawn prop overrides the in-front signal.
var SUPPORTED = "6k1/3r4/8/4P3/4N3/8/8/4K3 w - - 0 1";
var supd = MG.classify({ evalBefore: 50, evalAfter: -50, secondBestCp: 30,
  bestUci: "e4d6", playedUci: "e4d6", beforeFen: SUPPORTED });
eq("pawn-supported knight in front of a rook -> NOT outpost (pawn prop wins)", supd.special, null);
// Deep, unsupported knight to the 6th but NOT in front of an enemy major -> nothing.
var NOMAJOR = "6k1/8/8/8/4N3/8/8/4K3 w - - 0 1";
var noMaj = MG.classify({ evalBefore: 30, evalAfter: -30, secondBestCp: 10,
  bestUci: "e4d6", playedUci: "e4d6", beforeFen: NOMAJOR });
eq("deep unsupported knight but no enemy major behind -> NOT outpost", noMaj.special, null);
// A knight to the 7th that GIVES CHECK (here in front of the c8 rook) is an obvious fork, never an Outpost.
var CHECKOUT = "2rqk3/8/8/1N6/8/8/8/4K3 w - - 0 1";
var chk = MG.classify({ evalBefore: 60, evalAfter: -60, secondBestCp: 20,
  bestUci: "b5c7", playedUci: "b5c7", beforeFen: CHECKOUT });
eq("checking knight to the 7th in front of a rook -> NOT an Outpost (a check is obvious)",
   /^outpost/.test(chk.specialReason || ""), false);
// NEW (2026-08): the moved piece must NOT attack an enemy major. A fork/attack on a
// queen or rook is the first thing a player calculates, never a subtle positional find.
// OCTOPUS with White's f1-rook shifted to e5 (material still full: d1 + e5 = two rooks):
// the same Nd3 now attacks that rook, so it is a fork, not an outpost.
var FORK = "r2qr1k1/5ppp/p4n2/1pbPRbB1/1n6/N1N2B2/PP1Q1PPP/3R2K1 b - - 0 16";
var fork = MG.classify({ evalBefore: 47, evalAfter: -45, secondBestCp: 43,
  bestUci: "b4d3", playedUci: "b4d3", beforeFen: FORK });
eq("knight to 6th that ALSO attacks an enemy rook -> NOT outpost (a fork is obvious)", fork.special, null);
// NEW (2026-08): full material. The outpost only fires while nothing has been traded
// yet (both anchors are full-piece middlegames). OCTOPUS minus White's a3-knight: no
// longer a full complement, so the same Nd3 no longer qualifies.
var NOFULL = "r2qr1k1/5ppp/p4n2/1pbP1bB1/1n6/2N2B2/PP1Q1PPP/3R1RK1 b - - 0 16";
var noFull = MG.classify({ evalBefore: 47, evalAfter: -45, secondBestCp: 43,
  bestUci: "b4d3", playedUci: "b4d3", beforeFen: NOFULL });
eq("knight to 6th but a minor has been traded -> NOT outpost (full material required)", noFull.special, null);

// ============================================================================
// Draw-resource + two-layer Miss (2026-08). secondBestCp proves UNIQUENESS.
// ============================================================================

// Missed draw: a UNIQUE draw (only the best move holds) thrown into a loss -> Miss
// (Blunder + Missed Draw). The losing-side saving-resource case; no FEN needed.
var missedDraw = MG.classify({ evalBefore: 5, evalAfter: 300, evalBeforeStr: "cp 5",
  prevEvalCp: 0, secondBestCp: -400, bestUci: "a1a2", playedUci: "b1b2" });
eq("only-move draw thrown into a loss -> Miss", missedDraw.special, "miss");
eq("  ...reason missed_draw", missedDraw.missReason, "missed_draw");
eq("  ...objective grade intact (blunder)", missedDraw.grade, "blunder");
eq("  ...two-layer compact label",
   MG.formatMoveVerdict(missedDraw.grade, missedDraw.special, missedDraw.specialReason).compact,
   "Blunder ✗ Missed Draw");
eq("many moves draw, player loses -> NOT miss",
   MG.classify({ evalBefore: 5, evalAfter: 300, evalBeforeStr: "cp 5", prevEvalCp: 0,
     secondBestCp: -10, bestUci: "a1a2", playedUci: "b1b2" }).special, null);
eq("draw-loss without secondBestCp -> fail closed (NOT miss)",
   MG.classify({ evalBefore: 5, evalAfter: 300, evalBeforeStr: "cp 5", prevEvalCp: 0,
     bestUci: "a1a2", playedUci: "b1b2" }).special, null);

// Ordering: a missed forced mate is a Miss even while still overwhelmingly winning
// (missed_forced_mate must run BEFORE the winningHeld gate).
var missWinning = MG.classify({ evalBefore: 10000, evalAfter: -900,
  evalBeforeStr: "mate 4", evalAfterStr: "cp -900", bestUci: "a1a2", playedUci: "b1b2" });
eq("missed mate while still +9 -> Miss", missWinning.special, "miss");
eq("  ...reason missed_forced_mate", missWinning.missReason, "missed_forced_mate");

// Boundary: DRAW_EPS band (20 in, 21 out) and the loss hysteresis (-175 unique,
// -174 gap, -100 non-unique), tested via the FEN-free missed_draw path.
function md(evalBefore, secondBest) {
  return MG.classify({ evalBefore: evalBefore, evalAfter: 300, evalBeforeStr: "cp " + evalBefore,
    prevEvalCp: 0, secondBestCp: secondBest, bestUci: "a1a2", playedUci: "b1b2" });
}
eq("evalBefore 20 (in band) + unique -> missed_draw", md(20, -400).missReason, "missed_draw");
eq("evalBefore 21 (out of band) -> NOT miss", md(21, -400).special, null);
eq("second -175 (unique boundary) -> missed_draw", md(0, -175).missReason, "missed_draw");
eq("second -174 (hysteresis gap) -> NOT miss", md(0, -174).special, null);
eq("second -100 (non-unique boundary) -> NOT miss", md(0, -100).special, null);

// Invalid data -> fail closed, never crash.
eq("evalBefore NaN -> no draw badge",
   MG.classify({ evalBefore: NaN, evalAfter: 0, secondBestCp: -400, bestUci: "a1a2", playedUci: "b1b2" }).special, null);
eq("secondBestCp NaN in draw context -> no missed_draw",
   MG.classify({ evalBefore: 5, evalAfter: 300, evalBeforeStr: "cp 5", prevEvalCp: 0,
     secondBestCp: NaN, bestUci: "a1a2", playedUci: "b1b2" }).special, null);
eq("malformed mate string -> no crash, treated as no-mate",
   MG.classify({ evalBefore: 5, evalAfter: 300, evalBeforeStr: "mate x", prevEvalCp: 0,
     secondBestCp: -400, bestUci: "a1a2", playedUci: "b1b2" }).missReason, "missed_draw");

// Perspective: a black-to-move unique draw grades Great (mover-POV cp, colour-agnostic).
var KF8B = "r1b3k1/ppppbp1p/8/6p1/3P4/2P5/PP1N1PPP/4RBK1 b - - 0 1";
eq("black-to-move unique draw (0, 2nd -200) -> Great",
   MG.classify(greatInput(KF8B, "g8f8", -200, { evalBefore: 0, evalAfter: 0 })).special, "great");

// Reason codes on the existing Miss paths (squandered_gift is NOT "missed_win").
eq("squandered gift -> reason squandered_gift", miss.missReason, "squandered_gift");
eq("missed mate -> reason missed_forced_mate", missedMate.missReason, "missed_forced_mate");

// ============================================================================
// reconcileGame() — Stage 2 post-game reconciliation (synthetic records)
// ============================================================================
// Minimal review-record factory. provisionalSpecial mirrors special unless given
// (reconcile resets special <- provisionalSpecial, so both must agree up front).
var W = "8/8/8/8/8/8/8/K6k w - - 0 1";   // white to move
var B = "8/8/8/8/8/8/8/K6k b - - 0 1";   // black to move
var PA = "8/8/8/8/8/8/8/K6k w - - 0 1";  // draw position A (white)
var PB = "8/8/8/8/8/8/7K/8 w - - 0 1";   // draw position B (white, different key)
var PA_B = "8/8/8/8/8/8/8/K6k b - - 0 1";
var PB_B = "8/8/8/8/8/8/7K/8 b - - 0 1";
var SAC = { trigger: "sacrifice", sacrificeCp: 500 };
function rec(o) {
  var r = Object.assign({
    moveIndex: 0, fenBefore: W, uci: "a1a2", grade: "good",
    special: null, specialReason: null,
    mateOwnerBefore: null, mateOwnerAfter: null, deliversMate: false,
    moverEvalAfterCp: 0, drawResource: "not_draw", greatGapCp: null,
    brilliant: null, legendary: null,
  }, o);
  if (!("provisionalSpecial" in o)) r.provisionalSpecial = r.special;
  if (!("provisionalSpecialReason" in o)) r.provisionalSpecialReason = r.specialReason;
  return r;
}
function mateGreat(o) { return rec(Object.assign({ special: "great", specialReason: "engine_gap" }, o)); }
function mateBrill(o) { return rec(Object.assign({ special: "brilliant", specialReason: "sacrifice", brilliant: SAC }, o)); }
function drawGreat(o) { return rec(Object.assign({ special: "great", specialReason: "unique_draw_resource", drawResource: "unique" }, o)); }

// (a) defender escapes between two attacker mates -> TWO episodes (both greats survive)
var a0 = mateGreat({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w" });
var a1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: null });          // black escapes
var a2 = mateGreat({ moveIndex: 2, fenBefore: W, mateOwnerAfter: "w" });
MG.reconcileGame([a0, a1, a2]);
check("(a) escape splits episodes: both greats survive", a0.special === "great" && a2.special === "great", { a0: a0.special, a2: a2.special });
// contrast: NO escape (defender keeps the mate) -> one episode -> one demoted
var a0b = mateGreat({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w" });
var a1b = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w" });          // keeps mate
var a2b = mateGreat({ moveIndex: 2, fenBefore: W, mateOwnerAfter: "w" });
MG.reconcileGame([a0b, a1b, a2b]);
check("(a) no escape: one episode dedups to a single great",
  [a0b, a2b].filter(function (r) { return r.special === "great"; }).length === 1, { a0b: a0b.special, a2b: a2b.special });

// (a2) mate via the moverEvalAfterCp fallback (clamped server cache, no mateOwnerAfter)
var f0 = mateBrill({ moveIndex: 0, fenBefore: W, mateOwnerAfter: null, moverEvalAfterCp: 10000 });
var f1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: null, moverEvalAfterCp: -10000 });
var f2 = mateGreat({ moveIndex: 2, fenBefore: W, mateOwnerAfter: null, moverEvalAfterCp: 10000 });
MG.reconcileGame([f0, f1, f2]);
check("(a2) cp-clamp fallback forms the episode: sac kept, check demoted",
  f0.special === "brilliant" && f2.special === null, { f0: f0.special, f2: f2.special });

// (b) terminal checkmate move is IN the episode (deliversMate great deduped under the sac)
var b0 = mateBrill({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w" });
var b1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w" });
var b2 = mateGreat({ moveIndex: 2, fenBefore: W, mateOwnerAfter: "w", deliversMate: true });
MG.reconcileGame([b0, b1, b2]);
check("(b) delivering-mate great is included and demoted under the sac",
  b0.special === "brilliant" && b2.special === null && b2.reconciled && b2.reconciled.rule === "mate_episode_dedup", { b2: b2.reconciled });
// (b2) a mate-in-1 (episode starts and delivers on one ply) keeps its single badge
var bm = mateBrill({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w", deliversMate: true });
MG.reconcileGame([bm]);
eq("(b2) terminal mate-in-1 keeps its badge", bm.special, "brilliant");

// (c) black is the attacker (colour normalization); only attacker moves are candidates
var c0 = mateBrill({ moveIndex: 0, fenBefore: B, mateOwnerAfter: "b" });
var c1 = rec({ moveIndex: 1, fenBefore: W, mateOwnerAfter: "b" });           // white defends, keeps black's mate
var c2 = mateGreat({ moveIndex: 2, fenBefore: B, mateOwnerAfter: "b" });
MG.reconcileGame([c0, c1, c2]);
check("(c) black attacker: sac anchor kept, continuation demoted", c0.special === "brilliant" && c2.special === null, { c0: c0.special, c2: c2.special });

// (d) sac + routine follow-up check -> sac kept, check demoted, grade/provisional intact
var d0 = mateBrill({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w", grade: "best" });
var d1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w" });
var d2 = mateGreat({ moveIndex: 2, fenBefore: W, mateOwnerAfter: "w", grade: "excellent" });
MG.reconcileGame([d0, d1, d2]);
eq("(d) sac keeps Brilliant", d0.special, "brilliant");
eq("(d) routine check demoted to plain grade", d2.special, null);
eq("(d)   ...displayGrade falls back to objective grade", d2.displayGrade, "excellent");
eq("(d)   ...objective grade unchanged", d2.grade, "excellent");
eq("(d)   ...provisionalSpecial preserved for audit", d2.provisionalSpecial, "great");
check("(d)   ...reconciled records anchor + reason",
  d2.reconciled && d2.reconciled.fromSpecial === "great" && d2.reconciled.anchorMoveIndex === 0 && typeof d2.reconciled.episodeId === "number", d2.reconciled);

// (e) causal anchor (the move that CREATED the mate) beats a later higher-tier routine
var e0 = mateGreat({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w" });      // great, creates the mate
var e1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w" });
var e2 = mateBrill({ moveIndex: 2, fenBefore: W, mateOwnerAfter: "w" });      // brilliant, but only sustains
MG.reconcileGame([e0, e1, e2]);
check("(e) mate-creating Great is the anchor over a later sustaining Brilliant",
  e0.special === "great" && e2.special === null, { e0: e0.special, e2: e2.special });

// (e2) equal-tier forced-mate checks anchor on the EARLIEST (initiating) move, NOT
// the one closest to mate. Mirrors a Lichess puzzle: the opponent's ply creates the
// mate (so no attacker move gets `createsMate`), then two attacker Greats carry only
// mate-continuation telemetry. Guards the mate-distance tiebreak regression (a
// smaller mate distance must NOT outrank the earlier check).
var x0 = rec({ moveIndex: 0, fenBefore: B, mateOwnerAfter: "w" });               // opponent creates the mate (null->w), not a candidate
var x1 = mateGreat({ moveIndex: 1, fenBefore: W, mateOwnerAfter: "w", brilliant: { trigger: "mate_initiation", mateDistance: 3 } });
var x2 = rec({ moveIndex: 2, fenBefore: B, mateOwnerAfter: "w" });
var x3 = mateGreat({ moveIndex: 3, fenBefore: W, mateOwnerAfter: "w", brilliant: { trigger: "mate_initiation", mateDistance: 1 } });
MG.reconcileGame([x0, x1, x2, x3]);
check("(e2) equal-tier mate checks anchor earliest, not closest-to-mate",
  x1.special === "great" && x3.special === null, { x1: x1.special, x3: x3.special });

// (f) defender who blunders INTO mate is never an anchor candidate
var g0 = rec({ moveIndex: 0, fenBefore: W, mateOwnerAfter: null });
var g1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w", special: "great", specialReason: "engine_gap" }); // black hands white the mate
var g2 = mateBrill({ moveIndex: 2, fenBefore: W, mateOwnerAfter: "w", deliversMate: true });
MG.reconcileGame([g0, g1, g2]);
check("(f) defender's move is not the anchor; attacker's mate survives",
  g2.special === "brilliant" && g1.reconciled === null, { g1: g1.special, g2: g2.special });

// (g) missed_forced_mate closes the episode and is never demoted
var h0 = mateBrill({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w" });
var h1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w" });
var h2 = rec({ moveIndex: 2, fenBefore: W, mateOwnerAfter: null, special: "miss", specialReason: "missed_forced_mate", grade: "mistake" });
MG.reconcileGame([h0, h1, h2]);
check("(g) Miss untouched, sole sac survives", h2.special === "miss" && h0.special === "brilliant", { h0: h0.special, h2: h2.special });

// (h) a missing ply breaks the episode (fail closed) -> both greats survive
var m0 = mateGreat({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w" });
var m1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w" });
var m3 = mateGreat({ moveIndex: 3, fenBefore: W, mateOwnerAfter: "w" });      // ply 2 missing
MG.reconcileGame([m0, m1, m3]);
check("(h) missing ply splits the episode: both greats survive", m0.special === "great" && m3.special === "great", { m0: m0.special, m3: m3.special });

// (i) idempotent: running twice yields the same verdicts
var i0 = mateBrill({ moveIndex: 0, fenBefore: W, mateOwnerAfter: "w" });
var i1 = rec({ moveIndex: 1, fenBefore: B, mateOwnerAfter: "w" });
var i2 = mateGreat({ moveIndex: 2, fenBefore: W, mateOwnerAfter: "w" });
MG.reconcileGame([i0, i1, i2]);
var firstRun = [i0.special, i2.special].join(",");
MG.reconcileGame([i0, i1, i2]);
eq("(i) reconcileGame is idempotent", [i0.special, i2.special].join(","), firstRun);
eq("(i)   ...and the anchor is still Brilliant", i0.special, "brilliant");

// ---- draw suppression (repetition-aware) ----
// (j) two DISTINCT unique saves in one draw episode both survive
var j0 = drawGreat({ moveIndex: 0, fenBefore: PA, uci: "a1a2" });
var j1 = rec({ moveIndex: 1, fenBefore: PA_B, drawResource: "non_unique" });
var j2 = drawGreat({ moveIndex: 2, fenBefore: PB, uci: "h1h2" });            // different pos + move
MG.reconcileGame([j0, j1, j2]);
check("(j) two distinct unique saves both survive", j0.special === "great" && j2.special === "great", { j0: j0.special, j2: j2.special });

// (k) exact position repeat -> later unique-draw Great demoted
var k0 = drawGreat({ moveIndex: 0, fenBefore: PA, uci: "a1a2" });
var k1 = rec({ moveIndex: 1, fenBefore: PA_B, drawResource: "unique" });
var k2 = drawGreat({ moveIndex: 2, fenBefore: PA, uci: "c1c2" });            // SAME position as k0
MG.reconcileGame([k0, k1, k2]);
check("(k) repeated position demotes the later Great",
  k0.special === "great" && k2.special === null && k2.reconciled.rule === "draw_repetition", { k2: k2.reconciled });

// (l) same hold-move oscillation (different positions) -> later Great demoted
var l0 = drawGreat({ moveIndex: 0, fenBefore: PA, uci: "b1b3" });
var l1 = rec({ moveIndex: 1, fenBefore: PA_B, drawResource: "unique" });
var l2 = drawGreat({ moveIndex: 2, fenBefore: PB, uci: "b1b3" });            // same move, different position
MG.reconcileGame([l0, l1, l2]);
check("(l) repeated hold-move demotes the later Great", l0.special === "great" && l2.special === null, { l0: l0.special, l2: l2.special });

// (m) an `unknown` ply closes the draw episode (no cross-episode suppression)
var n0 = drawGreat({ moveIndex: 0, fenBefore: PA, uci: "b1b3" });
var n1 = rec({ moveIndex: 1, fenBefore: PA_B, drawResource: "unknown" });    // closes episode
var n2 = drawGreat({ moveIndex: 2, fenBefore: PA, uci: "b1b3" });            // same pos+move but new episode
MG.reconcileGame([n0, n1, n2]);
check("(m) unknown closes the draw episode -> both survive", n0.special === "great" && n2.special === "great", { n0: n0.special, n2: n2.special });

// (n) a `not_draw` ply closes the draw episode
var o0 = drawGreat({ moveIndex: 0, fenBefore: PA, uci: "b1b3" });
var o1 = rec({ moveIndex: 1, fenBefore: PA_B, drawResource: "not_draw" });
var o2 = drawGreat({ moveIndex: 2, fenBefore: PA, uci: "b1b3" });
MG.reconcileGame([o0, o1, o2]);
check("(n) not_draw closes the draw episode -> both survive", o0.special === "great" && o2.special === "great", { o0: o0.special, o2: o2.special });

// (o) a missing ply closes the draw episode (fail closed)
var q0 = drawGreat({ moveIndex: 0, fenBefore: PA, uci: "b1b3" });
var q2 = drawGreat({ moveIndex: 2, fenBefore: PA, uci: "b1b3" });            // ply 1 missing
MG.reconcileGame([q0, q2]);
check("(o) missing ply closes the draw episode -> both survive", q0.special === "great" && q2.special === "great", { q0: q0.special, q2: q2.special });

// (p) the two sides keep independent hold-Greats within one episode
var p0 = drawGreat({ moveIndex: 0, fenBefore: PA, uci: "wm" });
var p1 = drawGreat({ moveIndex: 1, fenBefore: PA_B, uci: "bm" });
var p2 = drawGreat({ moveIndex: 2, fenBefore: PA, uci: "wm" });              // white repeat -> demote
var p3 = drawGreat({ moveIndex: 3, fenBefore: PB_B, uci: "bm2" });          // black distinct -> survive
MG.reconcileGame([p0, p1, p2, p3]);
check("(p) per-side draw tracking",
  p0.special === "great" && p1.special === "great" && p2.special === null && p3.special === "great",
  { p0: p0.special, p1: p1.special, p2: p2.special, p3: p3.special });

// (q) draw suppression is idempotent
MG.reconcileGame([k0, k1, k2]);
check("(q) draw suppression idempotent", k0.special === "great" && k2.special === null, { k0: k0.special, k2: k2.special });

// non-interference: a lone Great outside any episode is untouched; grade never changes
var z0 = mateGreat({ moveIndex: 0, fenBefore: W, mateOwnerAfter: null, grade: "best" });  // not a mate, not a draw
MG.reconcileGame([z0]);
check("(z) lone great outside any episode is untouched", z0.special === "great" && z0.grade === "best" && z0.reconciled === null, z0);
// robustness: reconcile tolerates a sparse error-fallback record shape without crashing
var errRec = { moveIndex: 0, fenBefore: W, grade: "error", special: null, specialReason: null, provisionalSpecial: null, provisionalSpecialReason: null };
var threw = false;
try { MG.reconcileGame([errRec]); } catch (e) { threw = true; }
check("(z) sparse error record does not crash reconcile", !threw && errRec.special === null, { threw: threw });

console.log("\n" + pass + " passed, " + fail + " failed");
process.exit(fail ? 1 : 0);
