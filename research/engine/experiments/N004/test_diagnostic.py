import unittest
from diagnostic_metrics import consequence,checkpoints,BUDGETS
from run_student_diagnostic import summarize

class Tests(unittest.TestCase):
    def test_unknown_not_zero(self):
        p=dict(sign=1,moves=['a','b'],gaps=[100]*3)
        r=consequence(p,{str(n):'a' for n in BUDGETS}); self.assertEqual(r['weight'],1)
        r=consequence(p,{str(n):'b' if n==100000 else 'a' for n in BUDGETS}); self.assertGreater(r['weight'],3)
        r=consequence(p,{str(n):'c' for n in BUDGETS}); self.assertIsNone(r['weight']); self.assertIsNone(r['observed_inferior_budget'])
    def test_checkpoint(self):
        r=dict(move='a',checkpoints={'26':dict(status='cp',report=dict(cp=15,depth=26,pv=['a'])),'28':dict(status='bounded',report=None)})
        self.assertEqual(checkpoints(r,'a'),[15,None,None]); r['checkpoints']['26']['report']['lowerbound']=True
        with self.assertRaises(ValueError): checkpoints(r,'a')
    def test_empty(self):
        r=summarize([]); self.assertEqual(r['roots'],0); self.assertIsNone(r['mae_parent_cp']); self.assertEqual(r['production_accepted_labels'],0)
if __name__=='__main__': unittest.main()
