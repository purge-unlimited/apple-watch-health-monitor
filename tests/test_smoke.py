import importlib
import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class SmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        os.environ["HEALTH_DB"] = str(Path(cls.temp_dir.name) / "test.db")
        os.environ["HEALTH_LLM_API"] = "http://127.0.0.1:9/v1"
        cls.core = importlib.import_module("core")
        cls.core.init_db()

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

    def test_flat_payload_ingest_and_summary(self):
        today = date.today().isoformat()
        payload = {
            "date": today,
            "source": "test",
            "metrics": {
                "steps": 8000,
                "resting_hr": 58,
                "hrv": 50,
                "sleep_hours": 7.5,
            },
        }

        self.assertEqual(self.core.ingest(payload), 4)
        series = self.core.series_for(7)
        self.assertEqual(series["steps"][-1], (today, 8000.0))
        self.assertEqual(series["sleep_hours"][-1], (today, 7.5))

        summary = self.core.summarize_metrics()
        self.assertEqual(summary["resting_hr"]["latest"], 58.0)

    def test_health_auto_export_shape(self):
        today = date.today().isoformat()
        payload = {
            "data": {
                "metrics": [
                    {
                        "name": "step_count",
                        "units": "count",
                        "data": [
                            {"date": today + " 09:00:00", "qty": 1200},
                            {"date": today + " 18:00:00", "qty": 2300},
                        ],
                    },
                    {
                        "name": "heart_rate_variability_sdnn",
                        "units": "ms",
                        "data": [{"date": today + " 07:00:00", "qty": 47}],
                    },
                ]
            }
        }

        self.assertEqual(self.core.ingest(payload), 2)
        series = self.core.series_for(7)
        self.assertEqual(series["steps"][-1], (today, 3500.0))
        self.assertEqual(series["hrv"][-1], (today, 47.0))

    def test_context_report_falls_back_without_sending_notes_remotely(self):
        today = date.today().isoformat()
        self.core.ingest({"date": today, "metrics": {"sleep_hours": 6}})
        notes = [(1, today, "Synthetic travel note")]
        with patch.object(self.core, "LLM_API", "https://example.invalid/v1"), patch(
            "urllib.request.urlopen"
        ) as open_request:
            report = self.core.build_report(context_notes=notes)
            open_request.assert_not_called()
        self.assertFalse(report["llm"])
        self.assertIn(f"{today} [note #1]: Synthetic travel note", report["report"])
        with self.assertRaises(ValueError):
            self.core.build_report(save=True, context_notes=notes)
        self.assertNotIn("Synthetic travel note", self.core.build_report()["report"])

    def test_sample_payload_is_valid_json(self):
        with (ROOT / "sample_payload.json").open(encoding="utf-8") as handle:
            payload = json.load(handle)
        self.assertIn("metrics", payload)


if __name__ == "__main__":
    unittest.main()

