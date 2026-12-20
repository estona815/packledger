"""Compare mutually exclusive emergency loads without changing the snapshot."""
import csv
from datetime import date
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from allocation import plan


def accepted(result):
    return {o['order_id'] for o in result['orders'] if o['status'] == 'RESERVED'}


def compare(folder, offers):
    folder = Path(folder)
    original = accepted(plan(folder))
    results = []
    with Path(offers).open(encoding='utf-8', newline='') as stream:
        cases = list(csv.DictReader(stream))
    seen = set()
    for case in cases:
        key = case['offer']
        if not key or key in seen:
            raise ValueError('Missing or duplicate load')
        seen.add(key)
        date.fromisoformat(case['expires'])
        units = {p: int(case[p]) for p in ('PART001', 'PART004')}
        if min(units.values()) < 0 or sum(units.values()) != 96:
            raise ValueError('Each offer must fill exactly 96 slots')
        with TemporaryDirectory() as temp:
            work = Path(temp)
            for table in ('BOM', 'salesOrderLines', 'salesOrders', 'productInventory'):
                name = table + '.csv'
                (work/name).write_bytes((folder/name).read_bytes())
            with (work/'productInventory.csv').open('a', newline='') as out:
                writer = csv.writer(out)
                for part, qty in units.items():
                    if qty:
                        writer.writerow(['rescue-'+key+'-'+part, 'LOC-WARE-001', part,
                                         qty, 'Each', case['expires']+' 12:00:00'])
            after = accepted(plan(work))
        results.append(dict(**case, gained=sorted(after-original),
                            lost=sorted(original-after), net=len(after)-len(original)))
    return sorted(results, key=lambda r: (-r['net'], len(r['lost']), r['offer']))


def render(results):
    rows = []
    for r in results:
        ids = ''.join('<details><summary>'+str(len(r[k]))+' '+k+'</summary>'+
                      '<br>'.join(map(escape, r[k]))+'</details>' for k in ('gained','lost'))
        rows.append('<tr><th>'+escape(r['offer'])+'</th><td>'+r['PART001']+' / '+
                    r['PART004']+'</td><td>'+escape(r['expires'])+'</td><td><b>'+
                    format(r['net'],'+d')+'</b></td><td>'+ids+'</td></tr>')
    return """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>PackLedger | One truck</title><style>
body{font:17px/1.55 system-ui;color:#163538;background:#f5f6ee;margin:6vw auto;padding:0 4vw;max-width:1000px}
h1{font-size:clamp(34px,6vw,66px);line-height:1.04;letter-spacing:-.05em}
div{overflow:auto}table{border-collapse:collapse;width:100%;background:white}
td,th{padding:13px;text-align:left;border-bottom:1px solid #dce6dd;white-space:nowrap}
thead{background:#153b39;color:white}tbody tr:first-child{background:#dcf6cc}
summary{cursor:pointer;color:#075557}b{font-size:24px}small{letter-spacing:.12em}
</style><small>PACKLEDGER / 14 DEC 2026</small><h1>One truck. What goes on it?</h1>
<p>Six hypothetical 96-unit loads. Each arrives before allocation. Same request queue,
same expiry rule. Compare each separately with 126 baseline reservations.
Open the counts to see which orders change. A lost reservation needs a call before you switch.</p>
<div><table><thead><tr><th>Load</th><th>001 / 004</th><th>Expiry</th><th>Net orders</th><th>Order IDs</th></tr></thead>
<tbody>""" + ''.join(rows) + """</tbody></table></div>
<p>001 and 004 are component IDs. BOUNDARY tests the 21-day exclusion.
The ranking counts complete orders, not revenue. It assumes equal space per unit
and permits reallocation. These are simulations, not supplier offers.</p></html>"""


if __name__ == '__main__':
    outcomes = compare('data', 'rescue.csv')
    for r in outcomes:
        print(r['offer'], len(r['gained']), len(r['lost']), r['net'])
    with Path('run/rescue.html').open('x', encoding='utf-8') as f:
        f.write(render(outcomes))
