"""Unit tests of integration contracts using small toy inputs only."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from leadloom_integration.aggregates import (  # noqa: E402
    compare, group_summary, score_cohort, validate_csv_table,
)
from leadloom_integration.criteria import (  # noqa: E402
    criteria_csv, initial_criteria, manifest, set_criterion,
)


class IntegrationTests(unittest.TestCase):
    def test_nested_comparison_tolerates_roundoff(self):
        compare({"count": 3, "x": [{"a": 0.1 + 0.2}]}, {"count": 3, "x": [{"a": 0.3}]})

    def test_mismatch_is_rejected(self):
        for actual, expected in (
            ({"x": 1}, {"x": 2}), ({"extra": 1}, {}), ([1, 2], [1]), (1, True), ("1", 1),
            (float("nan"), 0.0),
        ):
            with self.subTest(actual=actual, expected=expected), self.assertRaises(ValueError):
                compare(actual, expected)

    def test_score_bin_edges(self):
        rows = [{"lead_score": str(value), "priority": "High" if value >= 60 else "Medium" if value >= 40 else "Low"}
                for value in (0, 39.999, 40, 59.999, 60, 100)]
        summary = score_cohort("Toy", rows)
        self.assertEqual(summary["leads"], 6)
        self.assertEqual(summary["priority_counts"], {"High": 2, "Medium": 2, "Low": 2})
        self.assertEqual(summary["score_bins"][9]["count"], 1)
        self.assertEqual(sum(b["count"] for b in summary["score_bins"][6:]), 2)

    def test_group_reconciliation(self):
        rows = [
            {"lead_score": "70", "priority": "High", "industry": "B"},
            {"lead_score": "30", "priority": "Low", "industry": "A"},
            {"lead_score": "50", "priority": "Medium", "industry": "A"},
        ]
        groups = group_summary(rows, "industry")
        self.assertEqual([row["industry"] for row in groups], ["A", "B"])
        self.assertEqual(sum(row["leads"] for row in groups), 3)
        self.assertEqual(sum(row["high_priority"] for row in groups), 1)

    def test_bad_score_is_rejected(self):
        with self.assertRaises(ValueError):
            score_cohort("Toy", [{"lead_score": "101", "priority": "High"}])

    def test_feature_csv_reconciliation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.csv"
            expected = [{"feature": "x", "coefficient": 0.3, "repeats": 10}]
            path.write_text("feature,coefficient,repeats\nx,0.3,10\n", encoding="utf-8")
            validate_csv_table(path, expected)
            path.write_text("feature,coefficient,repeats\nx,0.9,10\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_csv_table(path, expected)

    def test_criterion_states_are_explicit(self):
        rows = initial_criteria()
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(row["status"] == "PARTLY MET" for row in rows))
        set_criterion(rows, "AUC", "MET", "Toy result")
        self.assertIn("Toy result", criteria_csv(rows))
        with self.assertRaises(ValueError):
            set_criterion(rows, "FPR", "UNKNOWN", "Invalid")

    def test_missing_required_evidence_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
            manifest(Path(temp))


if __name__ == "__main__":
    unittest.main()
