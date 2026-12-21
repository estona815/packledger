"""Run the embedded method body against in-memory fixtures without an IRIS dependency."""
import io
from pathlib import Path
import unittest
from unittest.mock import patch


class ShipmentGate(unittest.TestCase):
    def review(self, content):
        source = Path('PackLedger.Clean.cls').read_text()
        body = source.split('Language = python ]\n{\n')[1].split('\n}')[0]
        ns = {}
        exec('def review(sample=0):\n' + body, ns)
        files = [io.StringIO('ID,Name\nSUP-0001,One\n'), io.StringIO(content)]
        with patch('builtins.open', side_effect=files):
            import json
            return json.loads(ns['review']())

    def test_gate(self):
        data = Path('exceptions.txt').read_text()
        result = self.review(data)
        self.assertFalse(result['ready'])
        self.assertEqual(result['repair'][0][1][3], 'Shipped')
        self.assertEqual([n for n, _ in result['quarantine']], list(range(3, 10)))
        self.assertEqual(result['accepted'], 2)
        self.assertTrue(self.review(data.splitlines()[0])['ready'])
        self.assertFalse(self.review(data.splitlines()[1])['ready'])
        self.assertFalse(self.review('')['ready'])

    def test_report_cap_does_not_cap_counts(self):
        report = self.review('bad\n' * 12)
        self.assertEqual(report['held'], 12)
        self.assertEqual(len(report['quarantine']), 10)
