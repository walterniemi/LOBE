import threading
import unittest
from forge_scheduler import schedule

class TestSchedule(unittest.TestCase):
    def test_three_pairs_overlap(self):
        barrier=threading.Barrier(3,timeout=3)
        accepted=[]
        def start(t):
            barrier.wait(); return t
        r=schedule(range(3),start=start,accept=lambda t,v:accepted.append(v),stopped=lambda:False,max_pairs=3)
        self.assertEqual(sorted(accepted),[0,1,2]);self.assertEqual(r['completed'],3)
    def test_batch_limit(self):
        accepted=[]
        r=schedule(range(10),start=lambda t:t,accept=lambda t,v:accepted.append(v),stopped=lambda:False,max_pairs=4)
        self.assertEqual(sorted(accepted),list(range(4)));self.assertEqual(r['reason'],'batch_limit')
    def test_stop_before_admission(self):
        r=schedule(range(10),start=lambda t:self.fail('launched'),accept=lambda t,v:None,stopped=lambda:True,max_pairs=10)
        self.assertEqual(r['admitted'],0)
    def test_failure_drains_admitted(self):
        accepted=[];barrier=threading.Barrier(3,timeout=3)
        def start(t):
            self.assertLess(t,3);barrier.wait()
            if t==0:raise RuntimeError('failed pair')
            return t
        # Ensure all three futures are observed before subsequent admissions
        # by limiting this test's admission budget to three.
        with self.assertRaisesRegex(RuntimeError,'failed pair'):
            schedule(range(8),start=start,accept=lambda t,v:accepted.append(v),stopped=lambda:False,max_pairs=3)
        self.assertEqual(sorted(accepted),[1,2])
    def test_deadline(self):
        times=iter([0,1])
        r=schedule(range(3),start=lambda t:self.fail('launched'),accept=lambda t,v:None,stopped=lambda:False,max_pairs=3,seconds=1,clock=lambda:next(times))
        self.assertEqual(r['reason'],'soft_deadline');self.assertEqual(r['admitted'],0)

    def test_migration(self):
        from forge_scheduler import compatible_inputs
        path='research/engine/experiments/N004/'
        old=dict(source_commit='old',sources={path+'run_forge_tournament.py':'a','other':'b'},engine='same',concurrency=2)
        new=dict(source_commit='new',sources={path+'run_forge_tournament.py':'c',path+'forge_scheduler.py':'d','other':'b'},engine='same',concurrency=2)
        self.assertTrue(compatible_inputs(old,new))
        self.assertFalse(compatible_inputs(old,dict(new,engine='changed')))
        self.assertFalse(compatible_inputs(old,dict(new,sources={**new['sources'],'other':'changed'})))

if __name__=='__main__':unittest.main()
