"""Real-data invariants: shared reservations, FEFO and atomic failures."""
import sys
import unittest
from collections import Counter
from pathlib import Path
from allocation import plan

DATA = Path('data')

class AllocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = plan(DATA)

    def test_conservation_and_atomic_failure(self):
        used = Counter()
        for order in self.result['orders']:
            if order['status'] == 'BLOCKED':
                self.assertEqual(order['picks'], [])
            for pick in order['picks']:
                used[pick['lot_id']] += pick['quantity']
                self.assertGreater(pick['expiry'], self.result['expiry_cutoff'])
        for lot in self.result['balances']:
            self.assertGreaterEqual(lot['remaining'], 0)
            self.assertAlmostEqual(lot['initial'], used[lot['id']] + lot['remaining'])

    def test_fefo_global(self):
        previous = {}
        for order in self.result['orders']:
            for pick in order['picks']:
                self.assertGreaterEqual(pick['expiry'], previous.get(pick['product'], ''))
                previous[pick['product']] = pick['expiry']

    def test_official_counts_and_boundary(self):
        self.assertEqual(len(self.result['orders']), 400)
        boundary = next(r for r in self.result['excluded_lots'] if r['id']=='7c6c1fec-05e8-4c04-864c-c1be8d6d942e')
        self.assertEqual(boundary['quantity'], 93)
        self.assertEqual(self.result, plan(DATA))

if __name__ == '__main__':
    if len(sys.argv)>1:
        DATA = Path(sys.argv.pop(1))
    unittest.main()
