import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from rescue import compare, render


class LoadTests(unittest.TestCase):
    def test_reallocation_and_expiry(self):
        cases = compare('data', 'rescue.csv')
        observed = {r['offer']: (len(r['gained']),len(r['lost']),r['net']) for r in cases}
        self.assertEqual(observed['BOUNDARY'], (0,0,0))
        self.assertEqual(observed['COOKIES_ONLY'], (43,4,39))
        self.assertEqual(observed['COOKIES_HEAVY'], (37,0,37))
        self.assertEqual(observed['CANES_ONLY'], (46,18,28))
        self.assertEqual(len(cases),6)
        self.assertEqual(render(cases).count('<details>'),12)
        for row in cases:
            self.assertFalse(set(row['gained']) & set(row['lost']))

    def test_overcapacity(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'bad.csv'
            p.write_text('offer,PART001,PART004,expires,priority\nX,48,49,2027-01-05,compare\n')
            with self.assertRaises(ValueError):
                compare('data', p)
