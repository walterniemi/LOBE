import unittest
from learning_yield import learning_summary, pv_prefix
from metrics import TIERS

def cp(v):
    return dict(cp=v,score_reported=True,nodes=100,pv=["a","b"])

def deep(v):
    return dict(nodes=200,checkpoints={d:dict(status="cp",report=dict(cp=v))
        for d in ("26","28","30")})

class YieldTests(unittest.TestCase):
    def test_common_and_cost(self):
        g=dict(root={"id":"p"},screen={"25000":{"nodes":20}},
            candidate_reference={"nodes":10},
            tiers={str(t):{"a":cp(100),"b":cp(0),"c":cp(20)} for t in TIERS},
            children={m:dict(static_eligible=m!="c",material_bucket=2,static_elapsed_seconds=.1)
                      for m in ("a","b","c")},
            deep=dict(reference={"nodes":200},forced={"a":deep(100),"b":deep(0),"c":deep(20)}))
        g["tiers"]["50000"]["b"]["upperbound"]=True
        r=learning_summary([g])
        self.assertEqual(r["total_search_nodes"],1730)
        self.assertEqual(r["deep_trainable_values"],2)
        self.assertEqual(r["deep_stable_trainable_pairs"],1)
        self.assertEqual(r["tiers"]["50000"]["static_compatible_labels"],1)
        self.assertEqual(r["tiers"]["1000000"]["common_audited_value_n"],1)
        self.assertEqual(r["tiers"]["1000000"]["common_audited_pair_n"],0)
        self.assertIsNone(r["accepted_production_labels"])
    def test_empty(self):
        r=learning_summary([])
        self.assertIsNone(r["deep_values_per_million_total_nodes"])
    def test_prefix(self):
        self.assertEqual(pv_prefix({"pv":["a","b"]},{"pv":["a","c"]}),1)
        self.assertIsNone(pv_prefix({},{"pv":["a"]}))

if __name__=="__main__":
    unittest.main()
