Class PackLedger.Calls Extends %RegisteredObject
{
/// Compare two dispatch policies against the same open shipments at snapshot close.
ClassMethod Compare() As %String [ Language = python ]
{
    import iris, json
    from collections import defaultdict
    from datetime import date
    cutoff = date(2026, 12, 11)
    groups = defaultdict(list)
    query = ("SELECT supplierId, uid, committedTimeOfArrival FROM SC_Data.SupplyShipment "
             "WHERE status = 'Shipped' AND actualTimeOfArrival IS NULL")
    for supplier, uid, stamp in iris.sql.exec(query):
        due = date.fromisoformat(str(stamp)[:10])
        if due <= cutoff:
            groups[supplier].append((due, uid))
    rows = []
    for supplier, entries in sorted(groups.items()):
        due, uid = min(entries)
        rows.append(dict(supplier=supplier, count=len(entries), oldest=uid,
                         ageDays=(cutoff-due).days))
    volume = sorted(rows, key=lambda r: (-r["count"], -r["ageDays"], r["supplier"]))
    age = sorted(rows, key=lambda r: (-r["ageDays"], -r["count"], r["supplier"]))
    return json.dumps(dict(total=sum(r["count"] for r in rows),
                           mostOpen=volume[:1], oldestFirst=age[:1], bySupplier=rows))
}
}
