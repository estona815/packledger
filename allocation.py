"""Conservative snapshot allocation; no incoming stock or alternative recipes."""
import csv
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path


def plan(folder, day='2026-12-14'):
    """Reserve complete open orders atomically, earliest requested shipment first.

    Expiry uses calendar days: only dates strictly later than day+21 qualify.
    Stock is a static snapshot, not a prediction of availability on `day`.
    """
    folder = Path(folder)
    cutoff = (date.fromisoformat(day) + timedelta(days=21)).isoformat()
    def rows(name):
        with (folder / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    def number(value):
        n = Decimal(value)
        if not n.is_finite() or n < 0:
            raise ValueError('Nonfinite or negative quantity')
        return n
    inventory = rows('productInventory')
    lots, excluded = [], []
    seen = set()
    for rownum, r in enumerate(inventory, 2):
        if r['id'] in seen:
            raise ValueError('Duplicate inventory ID: ' + r['id'])
        seen.add(r['id'])
        q = number(r['Quantity'])
        expiry = r['ExpirationDate'][:10]
        date.fromisoformat(expiry)
        lot = dict(id=r['id'], product=r['ProductId'], location=r['LocationId'],
                   source_row=rownum, expiry=expiry, initial=q, remaining=q)
        if expiry <= cutoff:
            excluded.append(dict(id=r['id'], source_row=rownum, product=r['ProductId'],
                                 quantity=float(q), expiry=expiry, reason='EXPIRY_WITHIN_21_DAYS_OR_EXPIRED'))
        else:
            lots.append(lot)
    lots.sort(key=lambda r: (r['expiry'], r['id']))
    recipes = defaultdict(list)
    for r in rows('BOM'):
        if r['Is Alternate'].strip().upper() == 'NO':
            q = number(r['Quantity'])
            if q == 0:
                raise ValueError('Zero BOM quantity')
            recipes[r['ProductId']].append((r['ItemId'], q))
    lines = defaultdict(list)
    for rownum, r in enumerate(rows('salesOrderLines'), 2):
        if r['Status'] == 'Active':
            lines[r['OrderId']].append((rownum, r))
    orders = sorted((r for r in rows('salesOrders') if r['Status']=='Open'),
                    key=lambda r: (r['RequestShipDate'], r['ID']))
    results = []
    for order in orders:
        needs = defaultdict(Decimal)
        unsupported = []
        for rownum, line in lines[order['ID']]:
            product = line['ProductId']
            if product not in recipes:
                unsupported.append(product)
            for part, per in recipes.get(product, []):
                needs[part] += number(line['Quantity']) * per
        available = defaultdict(Decimal)
        for lot in lots:
            if lot['location'] == 'LOC-WARE-001':
                available[lot['product']] += lot['remaining']
        shortages = {p: float(q-available[p]) for p,q in needs.items() if q>available[p]}
        ok = bool(needs) and not unsupported and not shortages
        picks = []
        if ok:
            for part, qty in sorted(needs.items()):
                for lot in lots:
                    if lot['product'] != part or lot['location'] != 'LOC-WARE-001':
                        continue
                    take = min(qty, lot['remaining'])
                    if take:
                        lot['remaining'] -= take
                        qty -= take
                        picks.append(dict(lot_id=lot['id'], source_row=lot['source_row'],
                                          product=part, quantity=float(take), expiry=lot['expiry']))
                    if not qty:
                        break
        results.append(dict(order_id=order['ID'], customer=order['CustomerId'],
                            requested_ship=order['RequestShipDate'],
                            committed_delivery=order['CommittedDeliveryDate'],
                            status='RESERVED' if ok else 'BLOCKED', shortages=shortages,
                            unsupported_products=unsupported, picks=picks,
                            source_line_rows=[n for n,_ in lines[order['ID']]]))
    return dict(schema='packledger.allocation.v1', day=day, expiry_cutoff=cutoff,
                assumptions=['Static supplied snapshot; no intervening movements',
                             'Only Open orders and Active lines; full-order atomic reservations',
                             'Earliest requested ship first, ID tie break; not optimal',
                             'Only primary BOM; no incoming, substitutions, finished-goods offset or labor capacity',
                             'Only LOC-WARE-001 stock; date-only expiry strictly after day+21'],
                orders=results, reserved_orders=sum(r['status']=='RESERVED' for r in results),
                blocked_orders=sum(r['status']=='BLOCKED' for r in results), excluded_lots=excluded,
                balances=[{**r,'initial':float(r['initial']),'remaining':float(r['remaining'])} for r in lots])
