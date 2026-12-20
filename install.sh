#!/usr/bin/env bash
set -Eeuo pipefail
c="${1:?Pass a fresh SCO Community Edition demo container name}"
docker exec "$c" mkdir /tmp/packledger
for f in PackLedger.*.cls run/stock.csv run/supply.txt run/humidity.json data/suppliers.csv; do
  docker exec -i "$c" sh -c "set -C; cat > /tmp/packledger/${f##*/}" < "$f"
done
{
cat <<'IR'
do $system.OBJ.LoadDir("/tmp/packledger","ck",.errors,"*.cls")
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
