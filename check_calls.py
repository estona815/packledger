"""Compare the live IRIS report on stdin against the flat-file snapshot."""
import csv
from datetime import date
import json
import sys

reports = [json.loads(line) for line in sys.stdin if line.startswith('{"total":')]
if len(reports) != 1:
    raise SystemExit("Expected one IRIS call report")
with open("run/supply.txt", encoding="utf-8") as source:
    late = [(supplier, due[:10], uid) for uid, supplier, po, status, due, arrival
            in csv.reader(source, delimiter="|")
            if status == "Shipped" and not arrival and due[:10] < "2026-12-12"]
rows = []
for vendor in sorted({s for s, _, _ in late}):
    matching = sorted((d, u) for s, d, u in late if s == vendor)
    day, shipment = matching[0]
    rows.append(dict(supplier=vendor, count=len(matching), oldest=shipment,
                     ageDays=(date(2026, 12, 11) - date.fromisoformat(day)).days))
if len(late) != 27 or reports[0] != dict(total=27, bySupplier=rows,
        mostOpen=[max(rows, key=lambda r: (r["count"], r["ageDays"]))],
        oldestFirst=[max(rows, key=lambda r: (r["ageDays"], r["count"]))]):
    raise SystemExit("Live results differ from the expected snapshot")
print("Matched all six suppliers, 27 open delays and both call policies.")
