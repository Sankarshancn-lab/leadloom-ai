import json
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
sys.path[:0] = [str(ROOT / "src"), str(PARENT / "week-04/src"), str(PARENT / "week-07/src")]
from leadloom_narrative.analytics import build_analytics


class NarrativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((ROOT / "reports/narrative_metrics.json").read_text(encoding="utf-8"))

    def test_raw_headlines(self):
        self.assertEqual(self.result["historical_observed"], self.result["raw_reconciliation"])
        self.assertEqual(self.result["historical_observed"]["leads"], 12000)
        self.assertEqual(self.result["historical_observed"]["converted"], 4773)

    def test_industry_and_priority_counts(self):
        r = self.result
        self.assertEqual(sum(x["leads"] for x in r["industry_summary"]), 5000)
        self.assertEqual(sum(x["high_priority"] for x in r["industry_summary"]), r["scoring_predicted"]["priority_counts"]["High"])
        self.assertEqual(sum(x["leads"] for x in r["priority_summary"]), 5000)

    def test_all_cohorts_reconcile(self):
        for r in self.result["industry_cohorts"]:
            self.assertEqual(sum(r["priority_counts"].values()), r["leads"])
            self.assertEqual(sum(x["count"] for x in r["score_bins"]), r["leads"])

    def test_recomputed_evidence(self):
        self.assertEqual(build_analytics(PARENT), self.result)

    def test_notebook_sql_and_narrative(self):
        n = json.loads((ROOT / "notebooks/week_08_analysis.ipynb").read_text(encoding="utf-8"))
        content = " ".join("".join(c["source"]) for c in n["cells"])
        self.assertIn("historical_summary.sql", content)
        self.assertIn("priority_summary.sql", content)
        self.assertIn("Business problem", content)
        self.assertTrue(all(c["outputs"] for c in n["cells"] if c["cell_type"] == "code"))


if __name__ == "__main__":
    unittest.main()
