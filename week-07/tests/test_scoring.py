import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
sys.path[:0] = [str(ROOT / "src"), str(PARENT / "week-04/src")]
from leadloom_crm.scoring import priority, rank_rows, validate_export, read_source
from leadloom_ml.model import digest


class ScoringTests(unittest.TestCase):
    def test_priority_boundaries(self):
        self.assertEqual([priority(x) for x in (0, 39.999, 40, 59.999, 60, 100)],
                         ["Low", "Low", "Medium", "Medium", "High", "High"])
        for x in (float("nan"), -1, 101):
            with self.assertRaises(ValueError):
                priority(x)

    def test_rank_ties_are_deterministic(self):
        rows = [{"lead_id": "B"}, {"lead_id": "A"}, {"lead_id": "C"}]
        ranked = rank_rows(rows, np.array([0.6, 0.6, 0.4]))
        self.assertEqual([r["lead_id"] for r in ranked], ["A", "B", "C"])
        self.assertEqual([r["rank"] for r in ranked], [1, 2, 3])

    def test_invalid_probability(self):
        with self.assertRaises(ValueError):
            rank_rows([{"lead_id": "A"}], np.array([1.1]))

    def test_actual_crm_integrity(self):
        root = PARENT
        export = root / "artifacts/crm_lead_scores.csv"
        source = read_source(root / "data/raw/p207_new_leads_to_score.csv")
        verified = validate_export(export, source)
        evidence = json.loads((ROOT / "reports/crm_export_evidence.json").read_text())
        self.assertEqual(verified["records"], 5000)
        self.assertEqual(verified["export_sha256"], evidence["export_sha256"])
        self.assertEqual(verified["priority_counts"], evidence["priority_counts"])
        self.assertEqual(sum(verified["priority_counts"].values()), 5000)
        self.assertEqual(sum(b["count"] for b in verified["score_distribution"]), 5000)
        self.assertEqual(evidence["model_sha256"], digest(root / "artifacts/leadloom_logistic.joblib"))

    def test_notebook_has_evidence_output(self):
        notebook = json.loads((ROOT / "notebooks/week_07_analysis.ipynb").read_text(encoding="utf-8"))
        self.assertEqual(notebook["nbformat"], 4)
        self.assertTrue(any(c.get("outputs") for c in notebook["cells"]))


if __name__ == "__main__":
    unittest.main()
