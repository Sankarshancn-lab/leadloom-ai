import json
import re
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (ROOT / "reports/dashboard_v1.html").read_text(encoding="utf-8")
        cls.status = json.loads((ROOT / "reports/week09_status.json").read_text(encoding="utf-8"))
        cls.data = json.loads((ROOT.parent / "week-08/reports/narrative_metrics.json").read_text(encoding="utf-8"))

    def test_no_unresolved_tokens_or_raw_ids(self):
        self.assertNotIn("{{", self.page)
        self.assertNotIn("NL0001", self.page)
        self.assertNotIn("LD0001", self.page)

    def test_embedded_cohorts_equal_evidence(self):
        payload = re.search(r'<script id="cohort-data" type="application/json">(.*?)</script>', self.page, re.S)
        self.assertEqual(json.loads(payload.group(1)), self.data["industry_cohorts"])
        self.assertIn('addEventListener("change"', self.page)

    def test_kpis_present(self):
        for label in ("ROC-AUC", "False-positive rate", "Observed historical results", "High priority", "Scored leads"):
            self.assertIn(label, self.page)

    def test_final_notebook_and_pending_peer(self):
        self.assertTrue(self.status["notebook_checks_met"])
        n = json.loads((ROOT / "notebooks/week_09_analysis.ipynb").read_text(encoding="utf-8"))
        self.assertEqual(len([c for c in n["cells"] if c["cell_type"]=="code"]), 5)
        self.assertFalse(self.status["peer_review_complete"])
        self.assertTrue(any(c["status"] == "pending" for c in self.status["checks"]))


if __name__ == "__main__":
    unittest.main()
