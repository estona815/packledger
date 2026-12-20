#!/usr/bin/env bash
set -Eeuo pipefail
c="${1:?fresh SCO container}"
report=$(bash install.sh "$c" 2>&1) || { echo "$report"; exit 1; }
echo "$report"
if grep -Eiq 'ERROR #|<[A-Z ]+>|failed|exception' <<< "$report"; then exit 1; fi
grep -q '258f96f8-0007-4008-9ec4-00623a2778ea' <<< "$report"
evidence=$(docker exec -i "$c" iris session IRIS -U SC <<'IR'
set r=##class(%SQL.Statement).%ExecDirect(,"SELECT COUNT(*) AS N FROM SC_Data.SupplyShipment WHERE actualTimeOfArrival IS NOT NULL") if r.%Next() write "arrivals=",r.N,!
set r=##class(%SQL.Statement).%ExecDirect(,"SELECT COUNT(*) AS N FROM SC_Core_Analytics_KPI.KpiDefinition WHERE name='PackLedgerLate'") if r.%Next() write "metric=",r.N,!
set r=##class(%SQL.Statement).%ExecDirect(,"SELECT COUNT(*) AS N FROM SC_Data.Issue WHERE source='PackLedger'") if r.%Next() write "issues=",r.N,!
zn "%SYS"
write "route=",##class(Security.Applications).Exists("/csp/packledger"),!
halt
IR
)
echo "$evidence"
for line in arrivals=1667 metric=1 route=1; do grep -Fxq "$line" <<< "$evidence"; done
if grep -q '"issues": \[{' run/humidity.json; then grep -Fxq 'issues=1' <<< "$evidence"; fi
