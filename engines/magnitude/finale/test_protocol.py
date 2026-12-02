import collections
import unittest
from protocol import placement_for, schedule, probe_jobs, should_stop_reviews, VARIANT


class ProtocolTests(unittest.TestCase):
    def test_schedule(self):
        tasks = schedule(list(range(30)), [VARIANT])
        self.assertEqual(len(tasks), 60)
        self.assertEqual(len({t['id'] for t in tasks}), 60)
        self.assertEqual(collections.Counter(t['color'] for t in tasks), {'white':30,'black':30})
        self.assertEqual(set(collections.Counter(t['round'] for t in tasks).values()), {2})
        self.assertEqual(tasks, schedule(list(range(30)), [VARIANT]))
        with self.assertRaises(ValueError): schedule([0]*30, [VARIANT])
        with self.assertRaises(ValueError): schedule(list(range(30)), ['other'])

    def test_cpu_and_probe(self):
        cpu = placement_for('0,1,2,3,4,5', '8,9,10,11', 4095)
        self.assertEqual((cpu['game_mask'], cpu['review_mask']), (63,3840))
        self.assertEqual(len(probe_jobs(cpu, list(range(6)), False)), 6)
        self.assertEqual(collections.Counter(j[0] for j in probe_jobs(cpu, list(range(6)), True)), {'game':6,'review':4})
        with self.assertRaises(ValueError): placement_for('0,1,2,3,4,5', '5,8,9,10', 4095)
        with self.assertRaises(ValueError): placement_for('0,1,2,3,4', '8,9,10,11', 4095)
        with self.assertRaises(ValueError): placement_for('0,1,2,3,4,5', '8,9,10,12', 4095)

    def test_review_stop(self):
        self.assertTrue(should_stop_reviews(False, [], {}, False, False))
        self.assertFalse(should_stop_reviews(False, [], {1:1}, False, False))
        self.assertFalse(should_stop_reviews(False, [1], {}, False, False))
        self.assertFalse(should_stop_reviews(True, [], {}, False, False))
        self.assertTrue(should_stop_reviews(True, [], {}, True, False))
        self.assertTrue(should_stop_reviews(False, [1], {}, False, True))


if __name__ == '__main__':
    unittest.main()
