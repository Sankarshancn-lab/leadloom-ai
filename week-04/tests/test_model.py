import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from leadloom_ml.model import FEATURES, evaluate, make_model


class ModelTests(unittest.TestCase):
    def test_threshold_inclusive(self):
        result = evaluate(np.array([0, 0, 1, 1]), np.array([0.2, 0.6, 0.6, 0.9]))
        self.assertEqual((result["tn"], result["fp"], result["fn"], result["tp"]), (1, 1, 0, 2))

    def test_invalid_probabilities(self):
        with self.assertRaises(ValueError):
            evaluate(np.array([0, 1]), np.array([0.2, 1.5]))

    def test_pipeline_unknown_category(self):
        X = np.array([["Retail", "Small", "Bulk quote", 1, 1, 5],
                      ["Retail", "Micro", "Product info", 5, 0, 2],
                      ["Healthcare", "Small", "Bulk quote", 2, 2, 8],
                      ["Healthcare", "Micro", "Product info", 8, 0, 1]], dtype=object)
        model = make_model().fit(X, [1, 0, 1, 0])
        self.assertEqual(model.named_steps["preprocessing"].n_features_in_, len(FEATURES))
        pred = model.predict_proba(X)
        self.assertTrue(np.allclose(pred.sum(axis=1), 1))

    def test_saved_acceptance_and_reconciliation(self):
        r = json.loads((ROOT / "reports/model_metrics.json").read_text())
        self.assertTrue(r["raw_database_reconciled"])
        self.assertTrue(r["split_disjoint"])
        self.assertEqual(r["features"], list(FEATURES))
        self.assertEqual([r["metrics"][s]["records"] for s in ("training", "validation", "test")], [7960, 2022, 2018])
        t = r["metrics"]["test"]
        self.assertEqual(t["tn"] + t["fp"] + t["fn"] + t["tp"], 2018)
        self.assertAlmostEqual(t["fpr"], t["fp"] / (t["fp"] + t["tn"]))
        self.assertGreaterEqual(t["roc_auc"], 0.72)
        self.assertLess(t["fpr"], 0.25)
        self.assertTrue(all(r["acceptance"].values()))


if __name__ == "__main__":
    unittest.main()
