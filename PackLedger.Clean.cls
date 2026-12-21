Class PackLedger.Clean Extends %RegisteredObject
{
/// Dry run. Never mutate the input or the operational shipment table.
ClassMethod Review(sample As %Boolean = 0) As %String [ Language = python ]
{
    import json, csv, re, collections
    from datetime import datetime
    from uuid import UUID
    with open('/tmp/packledger/suppliers.csv', encoding='utf-8-sig') as f:
        vendors = {row['ID'] for row in csv.DictReader(f)}
    file = 'exceptions.txt' if int(sample) else 'supply.txt'
    with open('/tmp/packledger/'+file, encoding='utf-8-sig') as f:
        raw = [line.rstrip('\r\n').split('|') for line in f]
    def canonical(value):
        try:
            return str(UUID(value.strip()))
        except ValueError:
            return None
    keys = collections.Counter(canonical(row[0]) for row in raw)
    clean, rejected, changes = [], [], []
    for number, fields in enumerate(raw, 1):
        reasons = []
        if len(fields) != 6:
            rejected.append([number, ['width']])
            continue
        uid, supplier, order, state, due, actual = [v.strip() for v in fields]
        uid, order = canonical(uid), canonical(order)
        if not uid or not order:
            reasons.append('identity')
        elif keys[uid] > 1:
            reasons.append('repeated shipment')
        if supplier not in vendors:
            reasons.append('supplier')
        state = {'shipped':'Shipped', 'delivered':'Delivered'}.get(state.lower())
        if not state or (state == 'Delivered') != bool(actual):
            reasons.append('status vs arrival')
        for label, stamp in [('commitment', due), ('arrival', actual)]:
            if label == 'arrival' and not stamp:
                continue
            try:
                if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}', stamp):
                    raise ValueError()
                date = datetime.fromisoformat(stamp)
                if label == 'arrival' and date >= datetime(2026,12,12):
                    reasons.append('future arrival')
            except ValueError:
                reasons.append(label)
        if reasons:
            rejected.append([number, reasons])
            continue
        corrected = [uid, supplier, order, state, due, actual]
        clean.append(corrected)
        if corrected != fields:
            changes.append([number, corrected])
    return json.dumps(dict(rows=len(raw), accepted=len(clean), repair=changes[:10],
                           repairs=len(changes), quarantine=rejected[:10],
                           held=len(rejected), ready=bool(clean) and not rejected and not changes))
}
}
