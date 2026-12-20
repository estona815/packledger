# PackLedger

**TL;DR** — Decide which holiday orders can be packed together. Replay CrunchCo's snapshot, inspect a blocked order down to a CSV row, and flag damp-air exposure in InterSystems Supply Chain Orchestrator. The Monday simulation reserves 126 whole orders out of 400 without spending a lot twice.

## Monday at the packing desk

1. Open run/dashboard.html after preparing the data. Filter blocked orders. Click an order ID for the component shortfall and source lines. Try a reserved order to see lot IDs and quantities.
2. Check PART001. Its 70 eligible units could supply 35 PROD002 baskets or 35 PROD007 baskets. Promising both would spend the same units twice. Reservations use earliest requested ship date then ID. A failed order releases every tentative pick. This is a feasible replay under the stated constraints, not a maximum or a shipping guarantee.
3. Compare PART004 against the API. Of 713 units only 140 qualify. The 93 expiring Jan 4 fail the strict date rule. The first qualifying lot contains 50 and expires Jan 14. The API reads the original snapshot before simulated reservations.
4. Review overdue suppliers separately from delivered ones. All 1,777 shipments join through line items to one purchase order each with matching supplier. 994 of 1,667 delivered by the promised timestamp, 673 late. Another 27 open shipments were overdue. The native SupplyShipmentCube metric PackLedgerLate uses its own **over eight hours late** band among delivered shipments. A one-hour delay counts against the dashboard but is inside the cube tolerance.
5. Inspect loading doors if outdoor humidity reaches 80% for three consecutive hours. Outdoor reanalysis cannot establish indoor damage. A dated SCO issue points to an inspection. No email is sent.

## Reproduce in a fresh demo environment

Use Python 3.9+, Bash and Docker. Use an empty disposable SCO Community Edition instance only. Installation loads sample records, rebuilds SupplyShipmentCube, registers a Business KPI, creates a password-authenticated REST route and imports the humidity issue. Never run against operational data.

    python3 -B prepare.py
    python3 -B -m unittest -v
    docker run -d --name packdemo --network none containers.intersystems.com/intersystems/supplychainorchestrator-community:2026.1-1.7.3
    docker exec packdemo iris list

Wait for running status and SC production startup, then run once from the repository root.

    bash verify.sh packdemo

Inspect the log and final counts. For a retry use a fresh instance and a new output directory (python3 -B prepare.py data run2). The installer uses run/ from the initial preparation. The static dashboard uses the same input files as the SCO importer and does not poll live state.

For HTTP access use the SCO service in the [official setup](https://github.com/intersystems-community/sco-community-setup-example) with its Web Gateway instead of the isolated demo. Pass its fresh SCO container name to verify.sh. Request GET /csp/packledger/lot/PART004 through the gateway with an authorized SC login. The isolated demo has no published ports. Inspect the same lookup directly in an SC session:

    docker exec -it packdemo iris session IRIS -U SC
    write ##class(PackLedger.Rest).Pick("PART004").%ToJSON(),!
    halt

Dec 11 snapshot projected to Dec 14 with no intervening movements. Only Open orders and Active lines, primary BOM, component inventory, no labor, substitutes, receipts or finished goods offsets. Expiry must be strictly after Jan 4. Only use the pinned fixture with the narrow import parser.

## Sources and authorship

[Contest data](https://github.com/isc-chlangle/sc-developer-contest-setup/tree/90f15b90705043aab2cd79092db925acc3604a62/dataset) fetched at runtime for the contest. [Open-Meteo](https://open-meteo.com/) hourly outdoor relative humidity, CC BY 4.0, aggregated to daily peak and exposure hours. If unavailable, check manually. MIT covers original code only. OpenAI Codex generated code, tests, analysis and documentation from the participant's warehouse QA brief. No model runs in the application.
