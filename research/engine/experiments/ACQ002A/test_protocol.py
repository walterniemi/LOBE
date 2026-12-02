import unittest
from protocol import qualified, summarize


def ref(m, scores, n=100, missing=False):
    return dict(move=m,nodes=n,checkpoints={str(d):dict(status='missing',report=None) if missing and d==30 else
        dict(status='cp',report=dict(depth=d,cp=s,pv=[m],mate=None,lowerbound=False,upperbound=False))
        for d,s in zip((26,28,30),scores)})


class Checks(unittest.TestCase):
    def test_stability(self):
        a,b=ref('a',[55,60,70]),ref('b',[0,0,0])
        self.assertEqual(qualified({'a':a,'b':b},['a','b'])['direction'],1)
        self.assertEqual(qualified({'a':a,'b':b},['b','a'])['direction'],-1)
        self.assertEqual(qualified({'a':ref('a',[55,-60,70]),'b':b},['a','b'])['direction'],0)

    def test_missing(self):
        self.assertEqual(qualified({'a':ref('a',[55,60,70],missing=True),'b':ref('b',[0,0,0])},['a','b'])['status'],'missing_or_bounded')

    def test_costs(self):
        a,b=ref('a',[55,60,70]),ref('b',[0,0,0])
        g=dict(root={'id':'r'},moves=['a','b'],discovery={'free':{'nodes':50}},cheap={'a':{'nodes':20},'b':{'nodes':20}},
               deep={'30000000':{'a':a,'b':b},'50000000':{'a':ref('a',[55,60,70],missing=True),'b':b}})
        r=summarize([g]); self.assertEqual(r['actual_experiment_nodes'],490)
        self.assertEqual(r['arms']['30000000']['standalone_nodes'],290)
        self.assertEqual(r['outcomes'],{'30m_only':1})


if __name__=='__main__': unittest.main()
