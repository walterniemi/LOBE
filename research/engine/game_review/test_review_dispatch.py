import threading
import unittest
from review_dispatch import dispatch


class DispatchTests(unittest.TestCase):
    def test_refill_before_slow_job_finishes(self):
        refill = threading.Event()
        results = []
        def start(j):
            if j == 0:
                if not refill.wait(3):
                    raise RuntimeError('slot was not refilled')
            elif j == 2:
                refill.set()
            return j
        dispatch(range(3), 2, lambda: False, start,
                 lambda j, r, e: results.append((j, r, e)))
        self.assertEqual(sorted(results), [(0, 0, None), (1, 1, None), (2, 2, None)])

    def test_stop_blocks_admission(self):
        dispatch(range(4), 6, lambda: True,
                 lambda j: self.fail('started despite stop'), lambda *a: None)

    def test_failure_stops_admission_and_drains(self):
        barrier = threading.Barrier(2, timeout=3)
        launched = []
        finished = []
        failure_seen = threading.Event()
        def start(j):
            barrier.wait()
            if j == 0:
                raise ValueError('expected')
            if not failure_seen.wait(3):
                raise RuntimeError('failure not processed')
            return j
        def finish(j, r, e):
            finished.append((j, r, e))
            if e:
                failure_seen.set()
        dispatch(range(5), 2, lambda: False, start, finish, launched.append)
        self.assertEqual(launched, [0, 1])
        self.assertEqual(len(finished), 2)
        self.assertIsInstance(finished[0][2], ValueError)
        self.assertEqual(finished[1], (1, 1, None))

    def test_six_slots(self):
        barrier = threading.Barrier(6, timeout=3)
        results = []
        def start(j):
            barrier.wait()
            return j
        dispatch(range(6), 6, lambda: False, start,
                 lambda j, r, e: results.append((j, r, e)))
        self.assertEqual(sorted(results), [(j, j, None) for j in range(6)])


if __name__ == '__main__':
    unittest.main()
