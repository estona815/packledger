"""Replay the CrunchCo snapshot day using outdoor reanalysis, never indoor claims."""
import csv
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

DAY = "2026-12-11"
THRESHOLD = 80
DURATION = 3


def weather(folder):
    report = dict(status="unavailable", source="Open-Meteo Historical Weather API (CC BY 4.0)",
                  url=None, warehouse=None, date=DAY, humidity_pct=None,
                  threshold_pct=THRESHOLD, hours_high=None, issues=[], error=None,
                  explanation="Peak outdoor 2 m relative humidity, UTC. Inspect after 3 consecutive "
                              "hours at or above 80% to filter isolated spikes. This is a demo "
                              "screening rule for damp air exposure, not an indoor measurement "
                              "or evidence of spoilage.")
    try:
        with (Path(folder) / "locations.csv").open(encoding="utf-8-sig", newline="") as f:
            row, = [r for r in csv.DictReader(f)
                    if r["Type"] == "Warehouse" and r["Status"] == "Active"]
        lat, lon = map(float, row["Coordinates"].split(","))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180 and row["ID"]):
            raise ValueError("Invalid warehouse")
        report["warehouse"] = row["ID"]
        report["url"] = "https://archive-api.open-meteo.com/v1/archive?" + urlencode(dict(
            latitude=lat, longitude=lon, start_date=DAY, end_date=DAY,
            hourly="relative_humidity_2m", timezone="UTC"))
        with urlopen(report["url"], timeout=6) as response:
            data = json.load(response)
        hours = data["hourly"]["time"]
        values = data["hourly"]["relative_humidity_2m"]
        if (data["hourly_units"]["relative_humidity_2m"] != "%" or data["utc_offset_seconds"] != 0
                or hours != [f"{DAY}T{i:02}:00" for i in range(24)]
                or not isinstance(values, list) or len(values) != 24
                or any(type(v) not in (int, float) or not 0 <= v <= 100 for v in values)):
            raise ValueError("Incomplete or invalid hourly data")
        high = [v >= THRESHOLD for v in values]
        report.update(status="ok", humidity_pct=max(values), hours_high=sum(high))
        for i in range(len(high)-DURATION+1):
            if all(high[i:i+DURATION]):
                report["issues"].append(dict(
                    id=f"RH-{row['ID']}-{DAY}", location_id=row["ID"], severity="warning",
                    title=f"Inspect moisture exposure at {row['Name']}",
                    detected_at=hours[i+DURATION-1]+"Z",
                    action="Check indoor humidity near loading doors and inspect cookie "
                           "packaging for moisture. Record findings before releasing affected lots."))
                break
    except (OSError, ValueError, KeyError, TypeError, AttributeError, csv.Error) as exc:
        report["error"] = f"{type(exc).__name__}: cannot verify exposure. Check warehouse sensor manually."
    return report
