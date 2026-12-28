import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ImportanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((ROOT / "reports/feature_importance.json").read_text())
        cls.model = json.loads((ROOT.parent / "week-04/reports/model_metrics.json").read_text())

    def test_model_provenance(self):
        self.assertEqual(self.r["model_sha256"], self.model["model_sha256"])
        self.assertEqual(self.r["validation_records"], 2022)
        self.assertAlmostEqual(self.r["validation_auc"], self.model["metrics"]["validation"]["roc_auc"])

    def test_rankings_cover_all_features(self):
        rows = self.r["permutation_importance"]
        self.assertEqual(set(r["feature"] for r in rows), set(self.model["features"]))
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows, sorted(rows, key=lambda r: r["mean_auc_drop"], reverse=True))
        self.assertTrue(all(r["repeats"] == 10 and r["std_auc_drop"] >= 0 for r in rows))

    def test_coefficient_odds_ratios(self):
        rows = self.r["coefficients"]
        self.assertEqual(len(rows), 12)
        for row in rows:
            self.assertAlmostEqual(row["odds_ratio"], math.exp(row["coefficient"]))
            self.assertTrue(row["reference_or_unit"])

    def test_new_quality(self):
        q = self.r["new_lead_quality"]
        self.assertEqual(q["records"], 5000)
        self.assertEqual(q["duplicate_ids"], 0)
        self.assertEqual(sum(q["missing_by_column"].values()), 0)
        self.assertTrue(all(not values for values in q["unseen_categories_vs_training"].values()))
        self.assertEqual(q["numeric"]["rfq_count"]["iqr_flags"], 479)


if __name__ == "__main__":
    unittest.main()
