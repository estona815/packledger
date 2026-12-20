"""Shipment-level on-time performance. All timestamps are source-local."""
import csv
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

AS_OF = date(2026, 12, 11)


def _rows(folder, table):
    with (Path(folder) / (table + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def _timestamp(raw):
    try:
        return datetime.fromisoformat(raw.strip())
    except (ValueError, AttributeError):
        return None


def report(folder):
    """One vote per shipment header, regardless of split orders or line count.

    Compare the supplier commitment, never the buyer's request or carrier ETA.
    Open obligations are visible but never mixed into the delivered denominator.
    Ambiguous duplicate IDs are excluded once per affected supplier.
    """
    results = {}
    for supplier in _rows(folder, "suppliers"):
        key = supplier["ID"]
        if not key or key in results:
            raise ValueError("Missing or duplicate supplier ID")
        results[key] = dict(supplier_id=key, name=supplier["Name"], delivered=0,
                            on_time=0, late=0, on_time_pct=None, overdue_open=0,
                            pending=0, excluded=0, exceptions=[])
    groups = defaultdict(list)
    for row in _rows(folder, "supplyShipments"):
        if row["SupplierId"] not in results:
            raise ValueError("Unmatched supplier for shipment " + row["ID"])
        if not row["ID"]:
            raise ValueError("Missing shipment ID")
        groups[row["ID"]].append(row)

    for shipment_id, rows in groups.items():
        for key, row in {r["SupplierId"]: r for r in rows}.items():
            out = results[key]
            due = _timestamp(row["CommittedDeliveryDate"])
            actual = _timestamp(row["DeliveryDate"])
            status = row["Status"]
            if len(rows) > 1:
                reason = "duplicate shipment ID"
            elif not due:
                reason = "missing or invalid commitment"
            elif status == "Delivered" and actual and actual.date() <= AS_OF:
                out["delivered"] += 1
                if actual <= due:
                    out["on_time"] += 1
                    continue
                out["late"] += 1
                reason = "late"
            elif status == "Shipped" and not row["DeliveryDate"]:
                if due.date() > AS_OF:
                    out["pending"] += 1
                    continue
                out["overdue_open"] += 1
                reason = "overdue open"
            else:
                reason = "invalid status or actual outside snapshot"
            if reason not in ("late", "overdue open"):
                out["excluded"] += 1
            out["exceptions"].append(dict(shipment_id=shipment_id, reason=reason,
                                          committed=row["CommittedDeliveryDate"],
                                          actual=row["DeliveryDate"]))
    for out in results.values():
        if out["delivered"]:
            out["on_time_pct"] = round(100 * out["on_time"] / out["delivered"], 2)
        out["exceptions"].sort(key=lambda e: (e["committed"], e["shipment_id"]))
    return [results[key] for key in sorted(results)]
