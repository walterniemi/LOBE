import unittest
from audit import interval,preference,deep_direction,analyze


def cp(v,**flags):
    return dict(cp=v,score_reported=True,nodes=10,**flags)


def deep(*v):
    return dict(checkpoints={d:dict(status='cp',report={'cp':x}) for d,x in zip(('26','28','30'),v)})


class AuditTests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(preference(cp(-306,lowerbound=True),cp(-454)),(1,148))
        self.assertEqual(preference(cp(-365),cp(-306,lowerbound=True)),(-1,59))
        self.assertEqual(preference(cp(-306,lowerbound=True),cp(-454),True),(0,None))
        self.assertEqual(preference(cp(25,lowerbound=True),cp(0,upperbound=True)),(1,25))
        self.assertEqual(preference(cp(24,lowerbound=True),cp(0,upperbound=True)),(0,None))
        self.assertEqual(preference(cp(100,lowerbound=True),cp(0,lowerbound=True)),(0,None))

    def test_invalid(self):
        for r in ({},cp(0,mate=2),cp(0,lowerbound=True,upperbound=True),{'cp':0}):
            self.assertIsNone(interval(r))
        self.assertEqual(interval(cp(0)),(0,0))

    def test_deep(self):
        self.assertEqual(deep_direction(deep(30,50,80),deep(0,0,0)),1)
        self.assertEqual(deep_direction(deep(30,-50,80),deep(0,0,0)),0)
        self.assertEqual(deep_direction(deep(30,50,80),{}),0)

    def test_counts(self):
        child=dict(static_eligible=True,child_fen='board w - - 0 1')
        g=dict(root={'id':'r','group':'ordinary'},candidates=['a','b'],children={'a':child,'b':child},
            screen={'25000':{'nodes':10}},candidate_reference={'nodes':10},
            tiers={str(t):{'a':cp(50,lowerbound=True),'b':cp(0)} for t in (50000,200000,1000000)})
        r=analyze([g])
        self.assertEqual(r['provisional_value_estimates'],3)
        self.assertEqual(r['distinct_root_move_value_examples'],1)
        self.assertEqual(r['static_eligible_board_keys'],1)
        self.assertEqual(r['total_search_nodes'],80)
        self.assertEqual(r['tiers']['50000']['additional']['predicted'],1)
        self.assertIsNone(r['tiers']['50000']['bound']['direction_accuracy'])
        self.assertEqual(r['adjacent_tier_agreement']['50000-200000']['agree']['predicted'],1)


if __name__=='__main__':
    unittest.main()
