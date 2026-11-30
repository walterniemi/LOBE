"""Regression checks for move/score alignment and bounded referee values."""
from contextlib import nullcontext
from types import SimpleNamespace
import unittest

import chess
import chess.engine

from benchmark_runner import analyse, grade_moves, loss_cp


class Stream:
    def __init__(self, best, lines):
        self.best, self.lines = best, lines

    def __iter__(self):
        return iter(self.lines)

    def wait(self):
        return SimpleNamespace(move=self.best)


class ScoresTest(unittest.TestCase):
    def test_reported_best_uses_its_own_bound_and_whole_search_counters(self):
        first, other = [chess.Move.from_uci(m) for m in ("e2e4", "d2d4")]
        def line(move, cp, **flags):
            return dict(score=chess.engine.PovScore(chess.engine.Cp(cp), chess.WHITE),
                        pv=[move], **flags)
        stream = Stream(first, [line(first, 12, lowerbound=True), line(first, 15),
                                line(other, 7, upperbound=True, nodes=100)])
        engine = SimpleNamespace(analysis=lambda *args, **kwargs: nullcontext(stream))
        result = analyse(engine, chess.Board(), chess.engine.Limit(nodes=100), iterations=True)
        self.assertEqual((result["move"], result["cp"], result["nodes"]), ("e2e4", 15, 100))
        self.assertFalse(result["lowerbound"] or result["upperbound"])
        self.assertEqual(len(result["uci_lines"]), 3)

    def test_referee_scores_each_distinct_move_once_at_the_same_limit(self):
        e4, d4 = [chess.Move.from_uci(m) for m in ("e2e4", "d2d4")]
        calls = []
        def search(board, limit, game, root_moves):
            self.assertEqual(limit.nodes, 100)
            calls.append((game, root_moves))
            move = root_moves[0] if root_moves else e4
            line = dict(score=chess.engine.PovScore(chess.engine.Cp(10), board.turn), pv=[move])
            return nullcontext(Stream(move, [line]))
        reference, forced = grade_moves(SimpleNamespace(analysis=search), chess.Board(),
                                        100, [e4.uci(), d4.uci(), d4.uci()])
        self.assertEqual(reference["move"], e4.uci())
        self.assertEqual(set(forced), {e4.uci(), d4.uci()})
        self.assertEqual([roots for _, roots in calls], [None, [d4], [e4]])
        self.assertEqual(len({game for game, _ in calls}), 3)

    def test_loss_preserves_sign_and_omits_mates_bounds_and_missing_scores(self):
        good = dict(cp=12, lowerbound=False, upperbound=False)
        self.assertEqual(loss_cp(good, dict(good, cp=18)), -6)
        for score in [dict(good, cp=None, mate=2), dict(good, cp=None),
                      dict(good, lowerbound=True), dict(good, upperbound=True)]:
            self.assertIsNone(loss_cp(good, score))
            self.assertIsNone(loss_cp(score, good))


if __name__ == "__main__":
    unittest.main()
