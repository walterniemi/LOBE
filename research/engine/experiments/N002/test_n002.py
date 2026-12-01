"""Fast synthetic regression gates, without starting any engine."""
import unittest
import numpy as np
from fit import fit, pairs, MAX_CHANGE
from corrections import summarize
from smallnet import trunc_div


class PilotTests(unittest.TestCase):
    def test_direction_and_drift(self):
        x=np.zeros((2,1024))
        x[0,0]=40
        x[1,0]=-40
        data=dict(x=x,base=np.zeros(2),y=np.array([100.,-100.]),
                  pairs=np.array([[0,1]]),sign=np.array([1.]))
        for rank in (False,True):
            for guarded in (False,True):
                kw=dict(initial=np.zeros(1024),quant_aware=guarded,
                        regularization=.01 if guarded else 0.)
                a=fit(data,rank,**kw)
                b=fit(data,rank,**kw)
                self.assertTrue(np.array_equal(a,b))
                self.assertGreater(a[0,0],0)
                self.assertLessEqual(np.max(abs(a)),MAX_CHANGE)
                self.assertEqual(np.count_nonzero(a),1)

    def test_qualified_pairs(self):
        def child(scores,status="cp"):
            return {"teacher":{"checkpoints":{
                str(d):{"status":status,"report":{"cp":v}}
                for d,v in zip((26,28,30),scores)}}}
        self.assertEqual(pairs([child([30,30,30]),child([0,0,0])]),[(0,1)])
        self.assertEqual(pairs([child([30,-30,30]),child([0,0,0])]),[])
        self.assertEqual(pairs([child([30,30,30],"bounded"),child([0,0,0])]),[])

    def test_corrections(self):
        r=summarize([dict(id="a",n0_cp=0,candidate_cp=20,teacher_cp=30),
                     dict(id="a",n0_cp=20,candidate_cp=0,teacher_cp=30)])
        self.assertEqual(r["roots"],1)
        self.assertEqual(r["improved"],1)
        self.assertEqual(r["worsened"],1)
        self.assertEqual(r["mae_n0"],r["mae_candidate"])
        self.assertEqual(summarize([]),{"children":0})

    def test_truncation(self):
        self.assertEqual(trunc_div(-7,3),-2)
        self.assertEqual(trunc_div(7,3),2)


if __name__=="__main__":
    unittest.main()
