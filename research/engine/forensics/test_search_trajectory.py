"""Standard-library tests for offline trajectory analysis."""
import unittest
from analyze_search_trajectory import analyze, reports, preference, regret_bounds, merge_grades


def score(cp, lo=False, hi=False):
    return dict(cp=cp, mate=None, lowerbound=lo, upperbound=hi, score_reported=True)


def line(n, move, bound=False):
    return dict(nodes=n, depth=n, pv=[move], lowerbound=bound, upperbound=False)


class TrajectoryTests(unittest.TestCase):
    def test_discovery_regression_recovery(self):
        sig = dict(move='a', lines=[line(10,'a'), line(20,'b'), line(30,'a'), line(50,'b'), line(101,'a',True)])
        r = analyze(sig,100,{'a':score(0),'b':score(100)},{'a','b'})
        self.assertEqual(r['discovery_nodes'],20)
        self.assertEqual(r['recoveries'][0]['recovery_latency'],20)
        self.assertEqual(r['retention_after_discovery'],60/80)
        self.assertEqual(r['observed_nodes'],90)
        self.assertEqual(r['observed_regret_lower_cp'],100/3)
        self.assertIsNone(r['regret_upper_cp'])
        self.assertEqual(r['final_bestmove'],'a')
        self.assertEqual(r['last_report'],'b')

    def test_provisional(self):
        sig = dict(lines=[line(10,'a'),line(20,'b',True),line(20,'c')])
        self.assertEqual([e['move'] for e in reports(sig,100,True)],['a','c'])
        self.assertEqual([e['move'] for e in reports(sig,100)],['a','c'])

    def test_bounds(self):
        scores = {'a':score(77,hi=True),'b':score(104,lo=True)}
        self.assertEqual(preference({'a','b'},scores),['b'])
        self.assertEqual(regret_bounds('a',{'a','b'},scores),(27,None))
        self.assertEqual(regret_bounds('b',{'a','b'},scores),(0,0))

    def test_missing(self):
        scores={'a':score(0)}
        self.assertEqual(preference({'a','b'},scores),[])
        self.assertEqual(regret_bounds('a',{'a','b'},scores),(0,None))
        self.assertIsNone(regret_bounds('b',{'a','b'},scores))

    def test_cache_conflict(self):
        with self.assertRaises(ValueError):
            merge_grades({('p','a'):score(1)},{('p','a'):score(2)})

    def test_nonmonotone(self):
        with self.assertRaises(ValueError):
            reports(dict(lines=[line(20,'a'),line(10,'b')]),100)


if __name__ == '__main__':
    unittest.main()
