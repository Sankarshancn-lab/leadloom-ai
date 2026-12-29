"""Unit tests using invented toy vectors, not project data."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from leadloom_fpr.metrics import (  # noqa: E402
    classify,
    evaluate_fixed_threshold,
    meets_fpr_target,
    reconcile_reference,
)


class FprMetricsTests(unittest.TestCase):
    def test_inclusive_score_60(self):
        np.testing.assert_array_equal(classify([0.599, 0.6, 0.601]), [False, True, True])

    def test_independent_confusion_and_denominators(self):
        result = evaluate_fixed_threshold([0, 0, 0, 1, 1], [0.1, 0.2, 0.6, 0.4, 0.9])
        self.assertEqual((result["tn"], result["fp"], result["fn"], result["tp"]), (2, 1, 1, 1))
        self.assertAlmostEqual(result["fpr"], 1 / 3)
        self.assertAlmostEqual(result["specificity"], 2 / 3)
        self.assertAlmostEqual(result["fnr"], 0.5)
        self.assertFalse(result["fpr_acceptance"])

    def test_strict_acceptance(self):
        self.assertTrue(meets_fpr_target(0.249999))
        self.assertFalse(meets_fpr_target(0.25))
        self.assertFalse(meets_fpr_target(0.250001))

    def test_invalid_probabilities(self):
        for bad in ([float("nan")], [float("inf")], [-0.1], [1.1], [], [[0.5]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                classify(bad)

    def test_invalid_fpr(self):
        for bad in (-0.01, 1.01, float("nan")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                meets_fpr_target(bad)

    def test_missing_negative_or_positive_class(self):
        for labels in ([1, 1], [0, 0], [0, 2], [0]):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                evaluate_fixed_threshold(labels, [0.4, 0.7])

    def test_no_predicted_positives(self):
        result = evaluate_fixed_threshold([0, 1], [0.2, 0.3])
        self.assertEqual(result["precision"], 0)
        self.assertEqual(result["recall"], 0)
        self.assertEqual(result["fpr"], 0)
        self.assertEqual(result["fnr"], 1)

    def test_reference_discrepancy(self):
        result = evaluate_fixed_threshold([0, 1], [0.1, 0.8])
        reconcile_reference(result, dict(result))
        with self.assertRaises(ValueError):
            reconcile_reference(result, {**result, "fpr": 0.1})
        with self.assertRaises(ValueError):
            reconcile_reference(result, {})


if __name__ == "__main__":
    unittest.main()
