import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DeepDiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((ROOT / "reports/deep_dive.json").read_text())
        cls.prev = json.loads((ROOT.parent / "week-05/reports/feature_importance.json").read_text())

    def test_raw_reconciliation(self):
        self.assertEqual(self.r["headline_raw"], self.r["headline_sql"])
        self.assertEqual(self.r["headline_raw"]["0"]["records"], 3005)
        self.assertEqual(self.r["headline_raw"]["0"]["converted"], 733)
        self.assertEqual(self.r["headline_raw"]["7"]["records"], 697)
        self.assertEqual(self.r["headline_raw"]["7"]["converted"], 616)

    def test_model_and_permutation_reconstruction(self):
        self.assertEqual(self.r["model_sha256"], self.prev["model_sha256"])
        for key in ("max_coefficient_difference", "max_permutation_difference",
                    "max_probability_reconstruction_error"):
            self.assertLess(self.r[key], 1e-10)

    def test_validation_segments_reconcile(self):
        rows = self.r["validation_industry_segments"]
        self.assertEqual(sum(r["records"] for r in rows), 2022)
        self.assertEqual(sum(r["converted"] for r in rows), 800)
        for r in rows:
            self.assertEqual(r["tn"] + r["fp"] + r["fn"] + r["tp"], r["records"])

    def test_sensitivity_scope_and_acceptance(self):
        s = self.r["sensitivity"]
        self.assertEqual(s["static_features"], ["industry", "company_size", "enquiry_type"])
        self.assertAlmostEqual(s["auc_difference"], s["full_feature_validation_auc"] -
                               s["static_only_validation_metrics"]["roc_auc"])
        self.assertTrue(self.r["all_checks_met"])
        self.assertEqual(len(self.r["acceptance_checklist"]), 7)
        self.assertTrue(all(r["met"] for r in self.r["acceptance_checklist"]))


if __name__ == "__main__":
    unittest.main()
