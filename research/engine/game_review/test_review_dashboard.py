import io
import tempfile
import unittest
from pathlib import Path
from review_dashboard import ReviewDashboard

JOB=dict(id='01-LOBE-N004-VALUE-white',variant='LOBE-N004-VALUE',round=1,color='white',result='1-0',points=1,plies=90)

class Tests(unittest.TestCase):
    def test_d15_and_d20(self):
        with tempfile.TemporaryDirectory() as d:
            q=ReviewDashboard(d,[JOB],{},6,lambda _:False,io.StringIO());q.launch(JOB)
            q.record(JOB['id']+' | position 15/90 | exact D15 | 9,999 nodes')
            self.assertEqual(q.snapshot()['active'][0]['position'],15)
            q.record(JOB['id']+' | GREAT VERIFY ply 20 | exact D20')
            self.assertEqual(q.snapshot()['active'][0]['depth'],20)
            self.assertEqual(q.snapshot()['reviewed'],0)
    def test_only_complete_ratings(self):
        with tempfile.TemporaryDirectory() as d:
            q=ReviewDashboard(d,[JOB],{},6,lambda _:False,io.StringIO());q.launch(JOB)
            r=dict(complete=False,positions=20,total=91,game_rating={'white':{'rating':2000},'black':{'rating':1900}})
            q.finish(JOB,r);self.assertIsNone(q.snapshot()['variants'][JOB['variant']]['rating_delta'])
            q.finish(JOB,dict(r,complete=True,positions=91));self.assertEqual(q.snapshot()['variants'][JOB['variant']]['rating_delta'],100)
            self.assertEqual(q.snapshot()['reviewed'],1);q.render();self.assertTrue((Path(d)/'review-live.json').exists())
    def test_failed_review_does_not_change_match(self):
        with tempfile.TemporaryDirectory() as d:
            q=ReviewDashboard(d,[JOB],{},6,lambda _:False,io.StringIO());q.launch(JOB);q.finish(JOB,error='test')
            s=q.snapshot();self.assertEqual(s['variants'][JOB['variant']]['wins'],1);self.assertEqual(s['reviewed'],0)
            self.assertIn('FAILED',s['events'][0])

if __name__=='__main__':unittest.main()
