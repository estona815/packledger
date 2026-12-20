import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from weather import DAY, weather


class WeatherTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        (self.folder / "locations.csv").write_text(
            'ID,Name,Type,Status,Coordinates\nX,X,Customer,Active,"0,0"\n'
            'W,Depot,Warehouse,Active,"40.264070, -76.795410"\n')

    def replay(self, values):
        data = dict(hourly=dict(time=[f"{DAY}T{i:02}:00" for i in range(24)],
                                relative_humidity_2m=values),
                    hourly_units=dict(relative_humidity_2m="%"), utc_offset_seconds=0)
        with patch("weather.urlopen", return_value=io.BytesIO(json.dumps(data).encode())):
            return weather(self.folder)

    def test_end_of_day_threshold(self):
        r = self.replay([79]*21+[80]*3)
        self.assertIn("latitude=40.26407", r["url"])
        self.assertEqual(r["issues"][0]["detected_at"], DAY+"T23:00Z")
        self.assertEqual(r["hours_high"], 3)

    def test_separate_spikes(self):
        r = self.replay([90, 90, 20]*8)
        self.assertEqual((r["status"], r["issues"]), ("ok", []))

    def test_daily_deduplication(self):
        self.assertEqual(len(self.replay([98]*24)["issues"]), 1)

    def test_unavailable(self):
        for values in ([100]*23, [99]*23+[None], [101]*24):
            self.assertEqual(self.replay(values)["status"], "unavailable")
        with patch("weather.urlopen", side_effect=TimeoutError):
            self.assertIsNone(weather(self.folder)["humidity_pct"])
