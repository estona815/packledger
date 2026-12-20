import json
import tempfile
import unittest
from pathlib import Path

from supplier import report


class SupplierTests(unittest.TestCase):
    def sample(self, rows):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "suppliers.csv").write_text("ID,Name\nB,No deliveries\nA,Shop\n")
            (base / "supplyShipments.csv").write_text(
                "ID,SupplierId,Status,CommittedDeliveryDate,DeliveryDate\n" + rows)
            return report(base)

    def test_boundary_and_open(self):
        a, b = self.sample(
            "1,A,Delivered,2026-12-11 09:00,2026-12-11 09:00\n"
            "2,A,Delivered,2026-12-11 09:00,2026-12-11 09:01\n"
            "3,A,Shipped,2026-12-11,\n4,A,Shipped,2026-12-12,\n")
        self.assertEqual(a["on_time_pct"], 50)
        self.assertEqual((a["delivered"], a["overdue_open"], a["pending"]), (2, 1, 1))
        self.assertEqual({e["shipment_id"] for e in a["exceptions"]}, {"2","3"})
        self.assertIsNone(b["on_time_pct"])

    def test_conflicting_headers_and_missing_dates(self):
        a, _ = self.sample(
            "1,A,Delivered,2026-12-01,2026-12-01\n"
            "1,A,Delivered,2026-12-01,2026-12-02\n"
            "2,A,Delivered,,2026-12-10\n3,A,Delivered,2026-12-01,2026-12-12\n")
        self.assertEqual((a["excluded"], a["delivered"]), (3, 0))

    def test_unknown_supplier(self):
        with self.assertRaises(ValueError):
            self.sample("1,C,Shipped,2026-12-11,\n")

    def test_snapshot_if_available(self):
        base = Path('data')
        if not (base / "supplyShipments.csv").exists():
            self.skipTest("Public snapshot not staged locally")
        rows = report(base)
        json.dumps(rows, allow_nan=False)
        self.assertEqual([sum(r[k] for r in rows) for k in
                          ("delivered","on_time","late","overdue_open","pending","excluded")],
                         [1667,994,673,27,83,0])
