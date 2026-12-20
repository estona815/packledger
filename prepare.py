"""Validate the snapshot before staging imports. No writes to SCO here."""
from pathlib import Path
import csv, json, sys
from urllib.request import urlopen
from allocation import plan
from supplier import report
from weather import weather

BASE = 'https://raw.githubusercontent.com/isc-chlangle/sc-developer-contest-setup/90f15b90705043aab2cd79092db925acc3604a62/dataset/'
def stage(folder, out):
    def rows(name):
        with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            return list(csv.DictReader(f))
    po={p['ID']:p['SupplierId'] for p in rows('purchaseOrders')}
    links={}
    for line in rows('supplyShipmentLines'):
        links.setdefault(line['ShipmentId'],set()).add(line['OrderId'])
    shipments=rows('supplyShipments')
    if len(links)!=len(shipments) or len(set(s['ID'] for s in shipments))!=len(shipments):
        raise ValueError('Shipment coverage or duplicate error')
    with (out/'supply.txt').open('x') as f:
        for s in shipments:
            order,=links[s['ID']]
            if po[order]!=s['SupplierId']: raise ValueError('PO supplier mismatch')
            print(s['ID'],s['SupplierId'],order,s['Status'],s['CommittedDeliveryDate'],s['DeliveryDate'],sep='|',file=f)
    with (out/'stock.csv').open('x') as f:
        f.write((folder/'productInventory.csv').read_text())
    w=weather(folder)
    with (out/'humidity.json').open('x') as f: json.dump(w,f)
    data=dict(allocation=plan(folder),suppliers=report(folder),weather=w)
    print('Orders covered:',data['allocation']['reserved_orders'],'Weather:',w['status'])
    with (out/'dashboard.html').open('x') as f:
        f.write(Path('dashboard.html').read_text().replace('__DATA__',json.dumps(data).replace('<',r'\u003c')))
if __name__=='__main__':
    folder=Path(sys.argv[1] if len(sys.argv)>1 else 'data')
    if not folder.exists():
        folder.mkdir()
        for name in 'productInventory BOM products salesOrders salesOrderLines supplyShipments purchaseOrders suppliers locations supplyShipmentLines purchaseOrderLines'.split():
            with urlopen(BASE+name+'.csv',timeout=30) as r, (folder/(name+'.csv')).open('xb') as f:
                f.write(r.read())
    out=Path(sys.argv[2] if len(sys.argv)>2 else 'run')
    out.mkdir()
    stage(folder,out)
