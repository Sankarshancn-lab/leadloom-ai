"""Unit and integration checks for Week 2, no external test libraries."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from leadloom_eda.analysis import (  # noqa: E402
    FEATURES, distribution, infer_type, parse_leads, response_band, summarize_numbers, visits_band,
)
from leadloom_eda.reporting import observations  # noqa: E402


class AnalysisTests(unittest.TestCase):
    def test_type_inference(self):
        for values, expected in [(["1", "2"], "integer"), (["0.5", "2"], "number"),
                                 (["2026-01-01"], "date"), (["Retail"], "text"), ([], "empty")]:
            self.assertEqual(infer_type(values), expected)

    def test_boundaries(self):
        self.assertEqual(response_band(6), "0–6 hours")
        self.assertEqual(response_band(12), ">6–12 hours")
        self.assertEqual(response_band(24), ">12–24 hours")
        self.assertEqual(response_band(24.01), ">24 hours")
        self.assertEqual(visits_band(10), "0–10 visits")
        self.assertEqual(visits_band(20), "11–20 visits")

    def test_stats(self):
        result = summarize_numbers([1, 2, 3, 4, 5])
        self.assertEqual(result["median"], 3)
        self.assertEqual(result["mean"], 3)
        self.assertEqual(result["iqr_outliers"], 0)

    def test_group_counts(self):
        rows = [{"rfq_count": 1, "converted": 1}, {"rfq_count": 1, "converted": 0}]
        record = distribution(rows, "rfq_count", outcomes=True)[0]
        self.assertEqual(record["count"], 2)
        self.assertEqual(record["conversion_rate"], 0.5)

    def test_reject_duplicate_and_invalid_values(self):
        fields = ["lead_id", *FEATURES]
        row = dict(zip(fields, ["L1", "Retail", "Small", "Bulk quote", "1", "2", "3"]))
        self.assertEqual(parse_leads(fields, [row], False)[0]["rfq_count"], 2)
        with self.assertRaises(ValueError):
            parse_leads(fields, [row, row], False)
        with self.assertRaises(ValueError):
            parse_leads(fields, [{**row, "rfq_count": "-1"}], False)
        with self.assertRaises(ValueError):
            parse_leads(fields, [{**row, "response_time_hours": "nan"}], False)


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((ROOT / "reports" / "eda_profile.json").read_text(encoding="utf-8"))

    def test_source_counts_and_quality(self):
        sources = self.result["sources"]
        self.assertEqual(len(sources), 5)
        self.assertEqual(sources["p207_leads.csv"]["rows"], 12000)
        self.assertEqual(sources["p207_new_leads_to_score.csv"]["rows"], 5000)
        for source in sources.values():
            self.assertEqual(source["duplicate_keys"], 0)
            self.assertEqual(source["duplicate_rows"], 0)
            self.assertEqual(sum(f["null_count"] for f in source["fields"]), 0)

    def test_all_distributions_reconcile(self):
        for scope, distributions in self.result["distributions"].items():
            for records in distributions.values():
                self.assertEqual(sum(r["count"] for r in records), self.result[scope]["records"])
                self.assertAlmostEqual(sum(r["share"] for r in records), 1)

    def test_development_conversions_reconcile(self):
        dev = self.result["development"]
        self.assertEqual(dev["records"], 7960)
        self.assertEqual(dev["cutoff_exclusive"], "2026-08-01")
        self.assertEqual(dev["converted"], 3175)
        for records in self.result["development_conversion"].values():
            self.assertEqual(sum(r["count"] for r in records), dev["records"])
            self.assertEqual(sum(r["converted"] for r in records), dev["converted"])
            for row in records:
                self.assertAlmostEqual(row["conversion_rate"], row["converted"] / row["count"])

    def test_observations_and_report(self):
        self.assertEqual(len(observations(self.result)), 5)
        report = (ROOT / "reports" / "week_02_eda_report.html").read_text(encoding="utf-8")
        for observation in observations(self.result):
            self.assertIn(observation["title"], report)
        self.assertIn("synthetic", report)

    def test_monthly_totals(self):
        monthly = self.result["historical"]["monthly_counts"]
        self.assertEqual(len(monthly), 12)
        self.assertEqual(sum(monthly.values()), 12000)


if __name__ == "__main__":
    unittest.main()
