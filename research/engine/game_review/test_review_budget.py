import unittest
from review_budget import select_jobs


def job(v, n, color, points, cause='board_supported'):
    return dict(id=f'{v}-{n}-{color}', variant=v, round=n, color=color, points=points, cause=cause)


class ReviewBudget(unittest.TestCase):
    def setUp(self):
        self.jobs = [job(v, n, color, points) for v in ('V', 'R', 'C') for n, points in ((1, 1), (2, .5), (3, 0), (4, 0), (5, 0)) for color in ('white', 'black')]

    def test_loss_priority_and_color_balance(self):
        chosen = select_jobs(self.jobs, {}, 4)
        self.assertEqual(len(chosen), 12)
        self.assertTrue(all(j['points'] == 0 for j in chosen))
        for v in ('V', 'R', 'C'):
            self.assertEqual(sum(j['variant'] == v and j['color'] == 'white' for j in chosen), 2)

    def test_existing_twelve_do_not_expand(self):
        existing = {j['id']: True for j in self.jobs if j['round'] <= 2}
        self.assertEqual({j['id'] for j in select_jobs(self.jobs, existing, 4)}, set(existing))

    def test_partial_counts_against_cap(self):
        existing = {j['id']: j['color'] == 'white' for j in self.jobs if j['round'] <= 2}
        self.assertEqual({j['id'] for j in select_jobs(self.jobs, existing, 4)}, set(existing))

    def test_historical_excess_no_new_work(self):
        existing = {j['id']: True for j in self.jobs if j['round'] <= 3}
        chosen = select_jobs(self.jobs, existing, 4)
        self.assertEqual(len(chosen), 12)
        self.assertTrue(all(j['id'] in existing for j in chosen))

    def test_time_forfeit_excluded_from_new_selection(self):
        j = job('V', 1, 'white', 0, 'time_forfeit')
        self.assertEqual(select_jobs([j], {}, 4), [])
        self.assertEqual(select_jobs([j], {j['id']: False}, 4), [j])

    def test_explicit_expansion_and_invalid_history(self):
        existing = {j['id']: True for j in self.jobs if j['round'] <= 2}
        self.assertEqual(len(select_jobs(self.jobs, existing, 6)), 18)
        with self.assertRaises(ValueError):
            select_jobs(self.jobs, {'missing': True}, 4)


if __name__ == '__main__':
    unittest.main()
