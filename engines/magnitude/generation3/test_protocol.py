import collections
import unittest
from protocol import placement_for, schedule, probe_jobs


class ProtocolTests(unittest.TestCase):
    def test_schedule(self):
        variants = list('ABCDEF')
        tasks = schedule(list(range(20)), variants)
        self.assertEqual(len(tasks), 240)
        self.assertEqual(len({t['id'] for t in tasks}), 240)
        self.assertEqual(set(collections.Counter((t['variant'], t['color']) for t in tasks).values()), {20})
        self.assertEqual(set(collections.Counter((t['round'], t['variant']) for t in tasks).values()), {2})
        self.assertEqual(tasks, schedule(list(range(20)), variants))
        with self.assertRaises(ValueError): schedule([0]*20, variants)
        with self.assertRaises(ValueError): schedule(list(range(20)), ['A']*6)

    def test_placement_and_probe(self):
        cpu = placement_for('0,1,2,3,4,5,6,7', '8,9,10,11', 4095)
        self.assertEqual((cpu['game_mask'], cpu['review_mask']), (255, 3840))
        self.assertEqual(len(probe_jobs(cpu, list(range(8)), False)), 8)
        jobs = probe_jobs(cpu, list(range(8)), True)
        self.assertEqual(collections.Counter(j[0] for j in jobs), {'game':8,'review':4})
        self.assertEqual({j[2] for j in jobs if j[0]=='review'}, {3840})
        with self.assertRaises(ValueError): placement_for('0,1,2,3,4,5,6,7', '7,8,9,10', 4095)
        with self.assertRaises(ValueError): placement_for('0,1,2,3', '8,9,10,11', 4095)
        with self.assertRaises(ValueError): placement_for('0,1,2,3,4,5,6,7', '8,9,10,12', 4095)
        with self.assertRaises(ValueError): probe_jobs(cpu, [0]*8, True)


if __name__ == '__main__':
    unittest.main()
