/* GameScore: accuracy and Game Rating for a finished game, from the engine's
   evaluation after every ply.

   Ported unchanged from the scripts Game Rating was calibrated with, so the site
   and the calibration give identical numbers:
     scripts/grading/calibrate_accuracy.py   win_pct, move_acc, per_move, combine
     scripts/analytics/game_rating_v2.py     contested accuracy, the game-turning
                                             blunder cap, the anchors
     scripts/analytics/game_rating_v1.py     build_map: slopes, floor, cap
   The anchors were measured on Lichess's evaluations of September 2026 classical
   broadcast games; Stockfish 19 at the production setting was confirmed to give the
   same accuracy (scripts/analytics/evaluator_pilot.py, 2026-10-24).

   Game Rating V2 (owner, 2026-10-26):
     - the rating's accuracy counts CONTESTED moves only, from a position within 5
       pawns either way; moves in a decided position cannot lose winning chances and
       padded V1. The accuracy shown to players stays the whole game's.
     - a game-turning blunder, the player's own move from better than -1.5 to -3 or
       worse that is still -3 or worse after the reply, caps the rating: before move
       20 at 1400, before 23 at 1600, before 26 at 1800, before 30 at 2000.
     - a game is rated from 10 contested moves (V1: 20), so most beginner games get a
       rating (scripts/analytics/contested_threshold_study.py).
     - the floor is 400 (V1: 1000): with 1000, most beginner games read exactly 1000
       (scripts/analytics/lichess_classical_sample.py).

   Game Rating V3 (owner, 2026-10-27; scripts/analytics/game_rating_v3.py):
     - a move counts toward the rating unless the game was decided for the same side
       both before and after it (both beyond +5 pawns, or both beyond -5). V2 counted a
       move only from a position within 5 pawns, so throwing away a won position (+7
       into being mated) did not count at all. Anchors re-measured on the new rule.
     - a player who is checkmated, resigns or loses on time is rated at most the winner's
       rating minus RESULT_GAP, never below the floor. Applied after the anchors.

   Phase accuracy (2026-10-26): Lichess's divider splits the game into opening,
   middlegame and endgame; each side's accuracy is then reported per phase.

   `wcp` everywhere: White's centipawns after each ply, a forced mate as +-10000,
   ply 0 being White's first move. */
(function (root) {
  "use strict";

  const MATE = 10000;
  const CONTESTED = 500;      // beyond 5 pawns either way the game is decided
  const MIN_CONTESTED = 10;   // counted moves a side needs before its game is rated (V1: 20)
  const RESULT_GAP = 200;     // checkmated, resigned or lost on time: at most the winner's rating - 200
  const MIN_MOVES = 10;       // moves a side needs before accuracy is shown (game.js ACC_MIN_MOVES)
  const FLOOR = 400;          // V1: 1000; Lichess classical puts beginners' games at 270-420
  const CAP = 3000;
  // Each band's median accuracy over counted moves -> its mean rating, 1400-1599 up to
  // 2600+. V3 anchors (2026-10-27, game_rating_v3.py); V2's were 84.24 ... 95.19.
  const ANCHORS = [
    [83.85, 1528], [85.65, 1709], [87.25, 1903], [89.29, 2099],
    [91.32, 2300], [93.27, 2479], [94.9, 2666],
  ];
  // Game-turning blunder: from better than TURN_FROM to TURN_TO or worse, mover's view.
  const TURN_FROM = -150;
  const TURN_TO = -300;
  const TURN_CAPS = [[20, 1400], [23, 1600], [26, 1800], [30, 2000]];   // [before this move, cap]

  function winPct(cp) {
    const c = Math.max(-2000, Math.min(2000, cp));
    return 50 + 50 * (2 / (1 + Math.exp(-0.00368208 * c)) - 1);
  }

  function moveAcc(lost) {
    return Math.max(0, Math.min(100, 103.1668 * Math.exp(-0.04354 * Math.max(0, lost)) - 3.1669));
  }

  // [{ply, acc, win}] for every ply. Ply 0 opens from a nominal +25.
  function perMove(wcp) {
    return wcp.map(function (after, i) {
      const before = i === 0 ? 25 : wcp[i - 1];
      const lost = i % 2 === 0
        ? winPct(before) - winPct(after)                       // White moved
        : (100 - winPct(before)) - (100 - winPct(after));      // Black moved: mirror the view
      return { ply: i, acc: moveAcc(lost), win: winPct(after) };
    });
  }

  // Volatility-weighted mean of one side's move accuracies; parity 0 is White. With
  // `keep(ply)`, only those plies count; the weights still come from the whole game.
  function combine(rows, parity, keep) {
    const series = rows.map(function (r) { return r.win; });
    const n = series.length;
    if (!n) return null;
    const span = Math.max(2, Math.min(8, Math.ceil(n / 10)));
    let num = 0, den = 0, moves = 0;
    rows.forEach(function (r, k) {
      if (r.ply % 2 !== parity || (keep && !keep(r.ply))) return;
      const seg = series.slice(Math.max(0, k - span), Math.min(n, k + span + 1));
      let sd = 0;
      if (seg.length > 1) {
        const mean = seg.reduce(function (a, b) { return a + b; }, 0) / seg.length;
        sd = Math.sqrt(seg.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / seg.length);
      }
      const weight = Math.max(0.5, Math.min(12, sd));
      num += r.acc * weight;
      den += weight;
      moves++;
    });
    return den > 0 ? { accuracy: num / den, moves: moves } : null;
  }

  // V3: a move counts unless the game was decided for the same side before and after it.
  function counts(before, after) {
    return !((before > CONTESTED && after > CONTESTED) || (before < -CONTESTED && after < -CONTESTED));
  }

  // Moves this side made that count toward the rating.
  function contestedMoves(wcp, parity) {
    let count = 0;
    for (let i = parity; i < wcp.length; i += 2) {
      if (counts(i === 0 ? 25 : wcp[i - 1], wcp[i])) count++;
    }
    return count;
  }

  // Who lost by checkmate, resignation or on time, else null. `mated` is the side
  // checkmated in the final position, if any; `over` is the server's game-over text:
  // "<colour> resigned. Result: ..." or "Time out: <colour> loses on time (...)".
  function loserOf(over, mated) {
    if (mated === "white" || mated === "black") return mated;
    const m = /\b(white|black) (?:resigned|loses on time)\b/i.exec(String(over || ""));
    return m ? m[1].toLowerCase() : null;
  }

  // Game Rating V1: straight lines between the anchors, the end segments carried on,
  // then the floor and the cap.
  function gameRating(acc) {
    const last = ANCHORS.length - 1;
    const x = function (k) { return ANCHORS[k][0]; };
    const y = function (k) { return ANCHORS[k][1]; };
    let r;
    if (acc <= x(0)) {
      r = y(0) + (y(1) - y(0)) / (x(1) - x(0)) * (acc - x(0));
    } else if (acc >= x(last)) {
      r = y(last) + (y(last) - y(last - 1)) / (x(last) - x(last - 1)) * (acc - x(last));
    } else {
      let k = 0;
      while (acc > x(k + 1)) k++;
      r = y(k) + (y(k + 1) - y(k)) * (acc - x(k)) / (x(k + 1) - x(k));
    }
    return Math.round(Math.min(CAP, Math.max(FLOOR, r)));
  }

  // The side's first confirmed game-turning blunder: {move, cap}, or {move: null, cap: CAP}.
  // Confirmed means the position is still TURN_TO or worse after the opponent's reply.
  function turningBlunder(wcp, parity) {
    const sgn = parity === 0 ? 1 : -1;
    for (let i = parity; i < wcp.length - 1; i += 2) {
      const before = sgn * (i === 0 ? 25 : wcp[i - 1]);
      if (before > TURN_FROM && sgn * wcp[i] <= TURN_TO && sgn * wcp[i + 1] <= TURN_TO) {
        const move = Math.floor(i / 2) + 1;
        const hit = TURN_CAPS.find(function (c) { return move < c[0]; });
        return { move: move, cap: hit ? hit[1] : CAP };
      }
    }
    return { move: null, cap: CAP };
  }

  // Both sides: {accuracy, moves, contested, contestedAccuracy, turn, rating}. Accuracy
  // (the whole game's, the one shown) is null below MIN_MOVES; the rating, from the
  // accuracy over counted moves and capped by a game-turning blunder at move `turn`, is
  // null below MIN_CONTESTED counted moves. `loser` ("white" | "black", from loserOf) is
  // the side checkmated, resigning or losing on time: rated at most the winner's rating -
  // RESULT_GAP.
  function score(wcp, loser) {
    const rows = perMove(wcp);
    const isContested = function (ply) { return counts(ply === 0 ? 25 : wcp[ply - 1], wcp[ply]); };
    function side(parity) {
      const c = combine(rows, parity);
      const cc = combine(rows, parity, isContested);
      const contested = cc ? cc.moves : 0;
      const turn = turningBlunder(wcp, parity);
      const accuracy = c && c.moves >= MIN_MOVES ? c.accuracy : null;
      return {
        accuracy: accuracy,
        moves: c ? c.moves : 0,
        contested: contested,
        contestedAccuracy: cc ? cc.accuracy : null,
        turn: turn.move,
        rating: cc && contested >= MIN_CONTESTED ? Math.min(turn.cap, gameRating(cc.accuracy)) : null,
      };
    }
    const out = { white: side(0), black: side(1) };
    if (loser === "white" || loser === "black") {
      const lost = out[loser], won = out[loser === "white" ? "black" : "white"];
      if (lost.rating !== null && won.rating !== null) {
        lost.rating = Math.min(lost.rating, Math.max(FLOOR, won.rating - RESULT_GAP));
      }
    }
    return out;
  }

  // ── Game phases ──────────────────────────────────────────────────────────
  // Lichess's divider, ported unchanged from scalachess Divider.scala (MIT licence,
  // read 2026-10-26). A position is 64 entries, index file + 8 * rank (a1 = 0), each
  // null or a piece letter as in FEN ("P" White pawn, "n" Black knight, ...).
  const PHASES = ["opening", "middlegame", "endgame"];
  const MIN_PHASE_MOVES = 3;  // a side's moves in a phase before its phase accuracy is shown

  function fromFen(fen) {
    const pos = new Array(64).fill(null);
    String(fen).split(" ")[0].split("/").forEach(function (row, r) {
      let file = 0;
      for (const ch of row) {
        if (ch >= "1" && ch <= "8") file += +ch;
        else { pos[file + 8 * (7 - r)] = ch; file++; }
      }
    });
    return pos;
  }
  const isWhite = function (p) { return p !== null && p === p.toUpperCase(); };

  function majorsAndMinors(pos) {
    return pos.filter(function (p) { return p !== null && "kKpP".indexOf(p) === -1; }).length;
  }
  // A sparse back rank means the pieces have been developed.
  function backrankSparse(pos) {
    let white = 0, black = 0;
    for (let f = 0; f < 8; f++) {
      if (pos[f] !== null && isWhite(pos[f])) white++;
      if (pos[56 + f] !== null && !isWhite(pos[56 + f])) black++;
    }
    return white < 4 || black < 4;
  }
  function mixScore(y, white, black) {
    switch (white) {
      case 0:
        switch (black) {
          case 1: return 1 + y;
          case 2: return y < 6 ? 2 + (6 - y) : 0;
          case 3: return y < 7 ? 3 + (7 - y) : 0;
          case 4: return y < 7 ? 3 + (7 - y) : 0;
          default: return 0;
        }
      case 1:
        switch (black) {
          case 0: return 1 + (8 - y);
          case 1: return 5 + Math.abs(4 - y);
          case 2: return 4 + (7 - y);
          case 3: return 5 + (7 - y);
          default: return 0;
        }
      case 2:
        switch (black) {
          case 0: return y > 2 ? 2 + (y - 2) : 0;
          case 1: return 4 + (y - 1);
          case 2: return 7;
          default: return 0;
        }
      case 3:
        switch (black) {
          case 0: return y > 1 ? 3 + (y - 1) : 0;
          case 1: return 5 + (y - 1);
          default: return 0;
        }
      case 4:
        return black === 0 && y > 1 ? 3 + (y - 1) : 0;   // a group of 4 on the home row scores 0
      default:
        return 0;
    }
  }
  // How intermingled the two sides are, over the 49 overlapping 2x2 squares.
  function mixedness(pos) {
    let acc = 0;
    for (let y = 0; y < 7; y++) {
      for (let x = 0; x < 7; x++) {
        let white = 0, black = 0;
        [x + 8 * y, x + 1 + 8 * y, x + 8 * (y + 1), x + 1 + 8 * (y + 1)].forEach(function (sq) {
          if (pos[sq] !== null) { if (isWhite(pos[sq])) white++; else black++; }
        });
        acc += mixScore(y + 1, white, black);
      }
    }
    return acc;
  }
  // {middle, end, plies}: the position index (= plies played) where the middlegame and the
  // endgame start, or null. positions[0] is the start of the game.
  function divide(positions) {
    let middle = null, end = null;
    for (let i = 0; i < positions.length && middle === null; i++) {
      const p = positions[i];
      if (majorsAndMinors(p) <= 10 || backrankSparse(p) || mixedness(p) > 150) middle = i;
    }
    if (middle !== null) {
      for (let i = 0; i < positions.length && end === null; i++) {
        if (majorsAndMinors(positions[i]) <= 6) end = i;
      }
    }
    if (middle !== null && end !== null && middle >= end) middle = null;
    return { middle: middle, end: end, plies: positions.length };
  }

  // The phase of the move at `ply` (0 = White's first move): as on Lichess, the phase of the
  // position it leads to, so the move that creates the first middlegame position is a
  // middlegame move. null without a middlegame.
  function phaseOfMove(division, ply) {
    if (!division || division.middle === null) return null;
    const p = ply + 1;
    if (p < division.middle) return "opening";
    return division.end !== null && division.end <= p ? "endgame" : "middlegame";
  }

  // Each side's accuracy in each phase, our formula restricted to the phase's moves (the
  // weights still come from the whole game). Without a middlegame there are no phases. Each
  // phase: {accuracy | null below MIN_PHASE_MOVES, moves}.
  function phaseAccuracy(wcp, division) {
    if (!division || division.middle === null) return null;
    const rows = perMove(wcp);
    function side(parity) {
      const out = {};
      PHASES.forEach(function (phase) {
        const c = combine(rows, parity, function (ply) { return phaseOfMove(division, ply) === phase; });
        out[phase] = { accuracy: c && c.moves >= MIN_PHASE_MOVES ? c.accuracy : null, moves: c ? c.moves : 0 };
      });
      return out;
    }
    return { white: side(0), black: side(1) };
  }

  // Every count the game-over popup and /analysis show, in the order they show them. Legendary
  // is left out for now (owner, 2026-11-02): the site has no verifier, so it is never awarded.
  const MOVE_KINDS = [
    { key: "best", one: "Best", many: "Best" },
    { key: "excellent", one: "Excellent", many: "Excellent" },
    { key: "good", one: "Good", many: "Good" },
    { key: "inaccuracy", one: "Inaccuracy", many: "Inaccuracies" },
    { key: "mistake", one: "Mistake", many: "Mistakes" },
    { key: "blunder", one: "Blunder", many: "Blunders" },
    { key: "great", one: "Great", many: "Great", badge: true },
    { key: "brilliant", one: "Brilliant", many: "Brilliant", badge: true },
    { key: "miss", one: "Miss", many: "Misses", badge: true },
  ];

  // Per side, from the review's grades by ply: [{grade, cpl, book, special} | null]. A badge is
  // counted as well as the move's grade, never instead of it: a Great is still a Best.
  // avgCpl is the old review's average centipawn loss (a gain counts as 0). bookMoves is how
  // long the side stayed in book, so it stops at the first move out; leftBook says whether it
  // ever did. `sideOf(ply)` defaults to White on even plies.
  function moveStats(grades, sideOf) {
    const mover = sideOf || function (ply) { return ply % 2 === 0 ? "white" : "black"; };
    const blank = function () {
      const s = { graded: 0, avgCpl: null, bookMoves: 0, leftBook: false };
      MOVE_KINDS.forEach(function (k) { s[k.key] = 0; });
      return s;
    };
    const out = { white: blank(), black: blank() };
    const lost = { white: 0, black: 0 };
    (grades || []).forEach(function (g, ply) {
      if (!g) return;
      const side = mover(ply), s = out[side];
      s.graded++;
      lost[side] += Math.max(0, g.cpl || 0);
      if (MOVE_KINDS.some(function (k) { return k.key === g.grade; })) s[g.grade]++;
      if (MOVE_KINDS.some(function (k) { return k.badge && k.key === g.special; })) s[g.special]++;
      if (!s.leftBook) {
        if (g.book) s.bookMoves++;
        else s.leftBook = true;
      }
    });
    ["white", "black"].forEach(function (side) {
      if (out[side].graded) out[side].avgCpl = Math.round(lost[side] / out[side].graded);
    });
    return out;
  }

  root.GameScore = {
    MATE: MATE, MIN_CONTESTED: MIN_CONTESTED, MIN_MOVES: MIN_MOVES, PHASES: PHASES, RESULT_GAP: RESULT_GAP,
    MOVE_KINDS: MOVE_KINDS,
    winPct: winPct, moveAcc: moveAcc, perMove: perMove, combine: combine, counts: counts, loserOf: loserOf,
    contestedMoves: contestedMoves, turningBlunder: turningBlunder, gameRating: gameRating, score: score,
    fromFen: fromFen, divide: divide, phaseOfMove: phaseOfMove, phaseAccuracy: phaseAccuracy,
    moveStats: moveStats,
  };
})(typeof window !== "undefined" ? window : globalThis);
