#!/usr/bin/env bash
set -Eeuo pipefail
c="${1:?Pass a fresh SCO Community Edition demo container name}"
docker exec "$c" mkdir /tmp/packledger
for f in PackLedger.*.cls exceptions.txt run/stock.csv run/supply.txt run/humidity.json data/suppliers.csv; do
  docker exec -i "$c" sh -c "set -C; cat > /tmp/packledger/${f##*/}" < "$f"
done
audit=$(docker exec -i "$c" iris session IRIS -U SC <<'IR'
do $system.OBJ.LoadDir("/tmp/packledger","ck",.errors,"*.cls")
write ##class(PackLedger.Clean).Review(0),!
write ##class(PackLedger.Clean).Review(1),!
halt
IR
)
echo "$audit"
printf '%s\n' "$audit" | python3 -c '
import sys,json
live, sample = [json.loads(line) for line in sys.stdin if line.startswith("{")]
if not live["ready"] or live["accepted"] != 1777:
    raise SystemExit("Review staged shipments before import")
if sample["ready"] or sample["held"] != 7 or sample["repairs"] != 1:
    raise SystemExit("Cleansing control failed")
'
{
cat <<'IR'
do $system.Status.DisplayError(##class(PackLedger.Rest).ImportSnapshot("/tmp/packledger/stock.csv"))
do $system.Status.DisplayError(##class(PackLedger.Sync).Load("/tmp/packledger/supply.txt"))
IR
cat suppliers.iris
cat <<'IR'
do $system.Status.DisplayError(##class(PackLedger.Metrics).Build())
do $system.Status.DisplayError(##class(PackLedger.Sync).Alert("/tmp/packledger/humidity.json"))
write ##class(PackLedger.Rest).Pick("PART004").%ToJSON(),!
zn "%SYS"
set cfg("NameSpace")="SC",cfg("DispatchClass")="PackLedger.Rest",cfg("Enabled")=1,cfg("AutheEnabled")=32
do $system.Status.DisplayError(##class(Security.Applications).Create("/csp/packledger",.cfg))
write ##class(Security.Applications).Exists("/csp/packledger"),!
halt
IR
} | docker exec -i "$c" iris session IRIS -U SC
