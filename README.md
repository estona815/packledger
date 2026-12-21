# PackLedger

[Try the 96-slot truck in your browser](https://estona815.github.io/packledger/) · No login or installation. Compare **All canes** with **Best safe split**. One gains 46 new orders but breaks 18 promises. The other gains 42 and keeps every promise.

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

## One truck, 96 slots — can we keep every promise?

**Load 5 units of candy canes and 91 of gingerbread cookies.** This raises whole orders from 126 to 168 in the replay, while keeping all 126 original reservations. So does 6 / 90. A 2 / 94 load reaches the same total but displaces two orders. Counts alone would hide the difference.

After preparing the data, run these once from the repository root.

    python3 -B rescue.py
    python3 -B frontier.py

Open **run/rescue.html** to compare six synthetic emergency offers. Click a lost count to see the baseline orders displaced by a different allocation. Open **run/frontier.html** for every integer split of 96 units between PART001 and PART004. The allocator always starts from untouched stock. It ranks net gain first, then fewer displaced orders.

| Allocation (001 / 004) | Newly covered | Displaced | Net gain |
| --- | ---: | ---: | ---: |
| 96 / 0 | 46 | 18 | 28 |
| 0 / 96 | 43 | 4 | 39 |
| 24 / 72 | 37 | 0 | 37 |
| 2 / 94 | 44 | 2 | 42 |
| **5 / 91** | **42** | **0** | **42** |

The new offer table represents hypothetical equal-space units delivered before allocation. Its Jan 4 control expires exactly on the cutoff and gains zero orders. All 97 splits use Jan 5. The maximum applies only to these splits under the fixed queue and full-order policy. It does not optimize profit, route timing or load volume. The simulation never changes live reservations.

## One phone call before the loading dock opens

Sam has 27 overdue shipments still in transit at the close of December 11. Which supplier should get the first call? Ask SUP-0003 about nine shipments to cover the most open delays. If the oldest promise takes priority, call SUP-0004 instead. Its six include shipment b78908ef-5515-4f50-949d-a0eedda86a21, due December 2, nine calendar days earlier. The call list identifies exposure only. It does not predict how many shipments a call will recover.

After verify.sh, run this from the repository root. Substitute your container name for packdemo if needed.

    docker exec -i packdemo iris session IRIS -U SC <<'IR' | tee /dev/stderr | python3 -B check_calls.py
    write ##class(PackLedger.Calls).Compare(),!
    halt
    IR

Embedded Python reads the SC shipment table directly. Each policy breaks ties using the other criterion, then supplier ID. The checker independently reads the pipe-delimited snapshot and compares all six counts, oldest shipment IDs, calendar ages and both recommendations. No calls or messages are sent.

## Before Sam calls a supplier

A delivery marked Delivered without a timestamp can silently disappear from the overdue queue. [PackLedger.Clean](PackLedger.Clean.cls) implements the [Data cleansing tool kit idea DPI-I-600](https://ideas.intersystems.com/ideas/DPI-I-600) for the warehouse's six-field inbound shipment feed. It runs in IRIS before shipment import. Sam can send a line number and a specific reason back to the source team instead of guessing which promise was missed.

The tool checks field count, shipment and PO identifiers, repeated shipment IDs, supplier membership, shipment status, calendar timestamps and the snapshot cutoff. It proposes canonical IDs, whitespace cleanup and status casing. It never invents a delivery date. Both copies of a repeated shipment are held. Reports show the first ten repairs and the first ten quarantine cases with full counts. A repair still requires upstream correction before import. The fixed row count is a separate safeguard for this demo snapshot.

During installation, read the two JSON reports immediately after class loading.

* The staged feed passes with 1,777 accepted and no exceptions.
* [Nine synthetic controls](exceptions.txt) yield one unchanged row, one suggested repair and seven quarantines. Line 3 has no arrival, and lines 8 and 9 collide. These controls never enter SCO.

To inspect the controls again, run `write ##class(PackLedger.Clean).Review(1),!` in an IRIS session in SC. Use 0 for the staged feed. For a negative test in a separate working copy and another empty demo container, change only the first Shipped status in run/supply.txt to Delivered, leaving its arrival blank. Run install.sh. In our isolated run, row 1 was held for “status vs arrival”, installation stopped and `SELECT COUNT(*) FROM SC_Data.SupplyShipment` returned 0. Fix the upstream record and use a fresh demo environment. The installer does not roll back class loading.

## Technology Bonus Table

| Bonus Title | Proof | Added |
| --- | --- | :---: |
| Build Your Own Dataset | [Six original emergency loads](rescue.csv) form a new supplier-offer table. [Replay](rescue.py) consumes it and compares gained and displaced order IDs. [Tests](test_rescue.py) cover expiry and capacity. | + |
| Business Intelligence Visualization | | |
| Embedded Python | [IRIS call list](PackLedger.Calls.cls) ranks open delays by volume and age. [Reproduce both decisions](#one-phone-call-before-the-loading-dock-opens) and [cross-check against the snapshot](check_calls.py). | + |
| Docker Container Usage | [Isolated SCO configuration](compose.yaml), [installer](install.sh) and [readback](verify.sh). Use the Compose instructions below to look up the next eligible PART004 lot. | + |
| IPM Package Deployment | | |
| Online Demo | [Interactive truck planner](https://estona815.github.io/packledger/) — slide through all 97 outcomes from the [allocator replay](frontier.py). No credentials needed. | + |
| Implement an InterSystems Community Idea | [DPI-I-600](https://ideas.intersystems.com/ideas/DPI-I-600) · [IRIS shipment cleansing](PackLedger.Clean.cls), [import gate](install.sh), [tests](test_clean.py) and [warehouse replay](#before-sam-calls-a-supplier). | + |
| Find a Bug in Supply Chain Orchestrator | | |
| Complete the Survey | | |
| First Article on Developer Community | | |
| Second Article on Developer Community | | |
| Video | | |

### Browser demo verification

The slider selects precomputed results from the same planner used for the snapshot. One slot holds one pack of candy canes (12 ct) or gingerbread cookies (10 ct). Only aggregate counts are exported. The demo makes no live database queries. After preparing the data, run `python3 -B build_demo.py --check` to compare the full replay with the published file byte for byte.

### Docker Compose verification

Use this as an alternative to the docker run step above, after python3 -B prepare.py. Start a **fresh** Compose project in this folder.

    docker compose up -d
    docker compose exec -T sco iris list

Wait for IRIS to be running and SC to finish starting. Then run once.

    bash verify.sh "$(docker compose ps -q sco)"

Check for the PART004 lot with 50 units and Jan 14 expiry, 1,667 recorded arrivals, one metric and one route. A humidity issue is expected only when the historical weather check succeeds and its threshold is met. Stop the isolated service with docker compose stop.
