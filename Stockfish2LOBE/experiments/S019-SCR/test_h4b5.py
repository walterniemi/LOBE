"""Small deterministic unit tests; no engine or PGN required."""
import unittest
from h4b5_protocol import select,eligible,costs,PROTOCOL
from evaluate_h4b5 import comparison,stats

def trial(n,g,s,path,end,change=True,status=1):
    return dict(event=dict(ordinal=n,alpha=100,original=100-g,support=s,end=end),
                certificate=dict(status=status),updated=dict(path=path,probes=2 if path==2 else 0,moves=int(path==2)),
                plan=[dict(table=3,before=1,after=2 if change else 1)] if status==1 else [],
                original=dict(nodes=10))
def cp(a,b,c):return dict(zip(("26","28","30"),(a,b,c)))
def outcome(g,intervened=True,changed=True,unresolved=False):
    v=comparison(cp(0,0,0),cp(g,g,g+20 if unresolved else g))
    v.update(intervened=intervened,changed=changed)
    return v
def sample(nimp=3,nreg=1,unresolved=0):
    return [outcome(54) for _ in range(nimp)]+[outcome(-30) for _ in range(nreg)]+[
        outcome(10,unresolved=True) for _ in range(unresolved)]+[outcome(0,False,False) for _ in range(48-nimp-nreg-unresolved)]

class Tests(unittest.TestCase):
    def test_selection(self):
        rows=[trial(1,33,2,1,10000),trial(2,32,0,1,12000),trial(3,0,1,1,14000),trial(4,1,0,2,50000)]
        p=select(rows,"synthetic",100000)
        self.assertEqual(p["GAP"],2);self.assertEqual(p["MemoryGap"],3)
        self.assertIn(p["RANDOM"],(1,2,3));self.assertEqual(p,select(rows,"synthetic",100000))
        self.assertEqual(p["costs"]["GAP"]["trials"],2);self.assertEqual(p["costs"]["RANDOM"]["trials"],4)
        self.assertEqual(select([rows[1]],"x",100000)["match"],"same_only")
        self.assertEqual(select([],"x",100000)["match"],"none")
        self.assertEqual(select([rows[0]],"x",100000)["match"],"random_only")
    def test_costs(self):
        rows=[trial(1,3,0,1,10000),trial(2,5,1,2,11000,status=4),trial(3,5,1,1,12000,False)]
        self.assertFalse(eligible(rows[1]));self.assertFalse(eligible(rows[2]))
        d=costs(rows);self.assertEqual(d["certificate_attempts"],3);self.assertEqual(d["certificate_failures"],1)
        self.assertEqual(d["probes"],2);self.assertEqual(d["nonactionable_certificates"],1)
    def test_referee(self):
        self.assertEqual(comparison(cp(-289,-311,-320),cp(-243,-263,-266))["qualified_cp"],54)
        self.assertEqual(comparison(cp(0,1,0),cp(5,0,0))["verdict"],"no_material_difference")
        self.assertEqual(comparison(cp(0,0,0),cp(0,0,0))["verdict"],"no_material_difference")
        self.assertEqual(comparison(cp(0,0,0),cp(0,0,16))["risk_cp"],-75)
        self.assertEqual(comparison(cp(0,0,0),cp(None,20,25))["observed_cp"],25)
        self.assertEqual(comparison(cp(0,0,0),cp(-75,-75,-75))["verdict"],"major_regression")
    def test_gates(self):
        d=stats(sample());self.assertEqual(d["risk_mean"],2.75);self.assertTrue(d["utility_pass"])
        self.assertFalse(stats(sample(nimp=1,nreg=0))["utility_pass"])
        self.assertFalse(stats(sample(nreg=2))["utility_pass"])
        self.assertFalse(stats(sample(unresolved=1))["utility_pass"])
        self.assertEqual(stats(sample(unresolved=1))["unresolved"],1)
        self.assertEqual(stats(sample())["per_intervention"]["count"],4)

if __name__=="__main__":unittest.main()
