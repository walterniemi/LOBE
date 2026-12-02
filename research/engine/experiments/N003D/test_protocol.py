import unittest
from protocol import deep_pair,pair_result,report,replay_policies


def deep(m,values,missing=False):
    return dict(move=m,nodes=100,checkpoints={str(d):dict(status='missing',report=None) if missing and d==30 else
        dict(status='cp',report=dict(depth=d,cp=v,pv=[m],mate=None,lowerbound=False,upperbound=False))
        for d,v in zip((26,28,30),values)})


class Checks(unittest.TestCase):
    def test_stable_and_reversal(self):
        a,b=deep('a',[80,90,100]),deep('b',[40,50,60])
        self.assertEqual(deep_pair(a,b,['a','b']),(1,40,'stable'))
        self.assertEqual(deep_pair(b,a,['b','a']),(-1,-40,'stable'))
        self.assertEqual(deep_pair(deep('a',[80,0,100]),b,['a','b'])[2],'no_stable_margin')

    def test_null_and_wrong_move(self):
        self.assertEqual(deep_pair(deep('a',[80,90,100],True),deep('b',[0,0,0]),['a','b'])[2],'missing_or_bounded')
        self.assertEqual(deep_pair(deep('x',[80,90,100]),deep('b',[0,0,0]),['a','b'])[0],0)

    def test_pending_and_audit(self):
        p=dict(root='r',moves=['a','b'],provisional=None,inclusion_probability=.5)
        self.assertEqual(pair_result(p,{}, {})['outcome'],'pending')
        plan=dict(selected=[p],targets=['r/a','r/b'])
        d={'r/a':deep('a',[80,90,100]),'r/b':deep('b',[0,0,0])}
        self.assertEqual(report(plan,{},d)['audit_weighted_sample_fraction_bounds'],[1,1])
        d['r/a']=deep('a',[80,90,100],True)
        self.assertEqual(report(plan,{},d)['audit_weighted_sample_fraction_bounds'],[0,1])

    def test_replay_requires_complete_vault(self):
        with self.assertRaises(ValueError): replay_policies(dict(targets=['r/a']),{}, {},200000000)


if __name__=='__main__': unittest.main()
