import unittest
from candidate_metrics import interval,direction,stable_pair,root_metrics,summarize,nodes


def report(move,cp,*,lo=False,hi=False,n=50000):
    return dict(move=move,pv=[move],cp=cp,score_reported=True,
                lowerbound=lo,upperbound=hi,mate=None,nodes=n)


class Checks(unittest.TestCase):
    def test_bounds_and_unknown(self):
        self.assertEqual(direction(interval(report("a",80,lo=True),"a"),
                                   interval(report("b",40,hi=True),"b")),(1,40))
        self.assertEqual(direction(interval(report("a",80,hi=True),"a"),
                                   interval(report("b",40,lo=True),"b")),(0,None))
        self.assertIsNone(interval(report("a",80),"b"))
        self.assertIsNone(interval(report("a",80,lo=True,hi=True),"a"))
        self.assertIsNone(interval(dict(report("a",80),mate=1),"a"))

    def test_two_tier_stability(self):
        g={"50000":{"a":report("a",80),"b":report("b",40)},
           "200000":{"a":report("a",60),"b":report("b",35)}}
        self.assertEqual(stable_pair(g,"a","b")["min_gap_cp"],25)
        g["200000"]["a"]=report("a",0)
        self.assertIsNone(stable_pair(g,"a","b"))

    def test_shared_cost_and_distinct_pairs(self):
        g=dict(baseline_candidates=["a"],screen={"x":report("a",0,n=10)},
               reference=report("a",0,n=20),
               alternatives={"10000":report("b",0,n=11),"25000":report("b",0,n=25),"50000":None},
               children={"a":{"static_candidate":True,"board_key":"A"},"b":{"static_candidate":True,"board_key":"B"}},
               grades={str(t):{"a":report("a",90,n=t),"b":report("b",10,n=t)} for t in (50000,200000)})
        self.assertEqual(root_metrics(g)["possible_pairs"],0)
        r=root_metrics(g,10000)
        self.assertEqual(r["new_stable_pairs"],1)
        self.assertEqual(r["total_nodes"],500041)
        s=summarize([g,g])
        self.assertEqual(s["arms"]["10000"]["distinct_provisional_board_pairs"],1)
        self.assertEqual(s["arms"]["10000"]["provisional_pair_occurrences"],2)
        self.assertEqual(s["arms"]["10000"]["incremental_nodes"],500022)
        self.assertEqual(s["actual_experiment_search_nodes"],1000132)
        self.assertIsNone(s["qualified_production_pairs"])

    def test_rejects_missing_nodes(self):
        for value in (None,-1,True,1.2):
            with self.assertRaises(ValueError):
                nodes({"nodes":value})


if __name__=="__main__":
    unittest.main()
