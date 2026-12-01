import unittest
from run_referee import BUDGETS, MODES, plan, report_grid, signature

def grid():
    g={}
    for b in BUDGETS:
        for pid in ("a","b"):
            for mode in MODES:g[b,pid,mode]="e2e4"
    g[50,"a","warm"]="d2d4"
    g[100,"a","adaptive"]="g1f3"
    g[200,"b","warm"]="d2d4"
    return g

class RefereeAutomationTests(unittest.TestCase):
    def test_deduplicate_and_cap(self):
        g=grid();wanted,selected=plan(g,{},4)
        self.assertEqual(wanted["a"],{"e2e4","d2d4","g1f3"})
        self.assertEqual(len(selected),4)
        self.assertEqual(len(set(selected)),4)
        self.assertTrue(all(pid=="a" for pid,_ in selected[:3]))
    def test_resume(self):
        g=grid();wanted,selected=plan(g,{("a","d2d4"):{}},4)
        self.assertNotIn(("a","d2d4"),selected)
        self.assertEqual(len(selected),4)
    def test_missing_not_tie(self):
        g=grid();g[50,"a","adaptive"]=None
        report=report_grid(g,{})
        self.assertEqual(report["counts"]["50ms:adaptive vs cold"]["missing_search"],1)
        self.assertEqual(report["counts"]["50ms:warm vs cold"]["unresolved"],1)
    def test_all_cached(self):
        g=grid();wanted,_=plan(g,{},4)
        cache={(pid,m):{} for pid,ms in wanted.items() for m in ms}
        self.assertEqual(plan(g,cache,4)[1],[])
    def test_gate_requires_nodes(self):
        r={"status":"ok","move":"e2e4","info":[{"line":"info depth 10 seldepth 12 score cp 10 nodes 100001 nps 1 time 1 pv e2e4"}]}
        self.assertEqual(signature(r)[0],"e2e4")
        r["info"][0]["line"]=r["info"][0]["line"].replace("100001","99999")
        with self.assertRaises(ValueError):signature(r)

if __name__=="__main__":unittest.main()
