"""Pure scoring tests; run with Python standard library only."""
import unittest
from grade_search_metrics import compare, interval, summarize


def score(cp=None, lo=False, hi=False, mate=None, reported=True):
    return dict(cp=cp, lowerbound=lo, upperbound=hi, mate=mate, score_reported=reported)


class CompareTests(unittest.TestCase):
    def test_exact(self):
        r = compare('a', 'f', score(-50), score(20))
        self.assertEqual((r['verdict'], r['delta_cp']), ('f_better', 70))

    def test_separated_bounds(self):
        r = compare('a', 'f', score(20, hi=True), score(50, lo=True))
        self.assertEqual((r['verdict'], r['lower_cp'], r['upper_cp'], r['delta_cp']),
                         ('f_better', 30, None, None))

    def test_reverse_bounds(self):
        r = compare('a', 'f', score(50, lo=True), score(20, hi=True))
        self.assertEqual((r['verdict'], r['upper_cp']), ('a_better', -30))

    def test_overlap(self):
        self.assertEqual(compare('a', 'f', score(20, lo=True), score(50, lo=True))['verdict'], 'unresolved')

    def test_touching(self):
        self.assertEqual(compare('a', 'f', score(20, hi=True), score(20, lo=True))['verdict'], 'unresolved')

    def test_same_move(self):
        self.assertEqual(compare('a', 'a', score(mate=3), score(mate=3))['delta_cp'], 0)

    def test_equal_exact(self):
        self.assertEqual(compare('a', 'f', score(20), score(20))['verdict'], 'equal_score')

    def test_mate_and_missing(self):
        self.assertIsNone(interval(score(mate=3)))
        self.assertIsNone(interval(score(20, reported=False)))
        self.assertEqual(compare('a', 'f', score(20), score(mate=3))['verdict'], 'unresolved')

    def test_summary(self):
        rows = [compare('a', 'f', score(0), score(20)), compare('a', 'a', score(0), score(0)),
                compare('a', 'f', score(0, lo=True), score(20, lo=True))]
        r = summarize(rows)
        self.assertEqual((r['pairs'], r['exact_n'], r['median_delta_cp']), (3, 2, 10))


if __name__ == '__main__':
    unittest.main()
