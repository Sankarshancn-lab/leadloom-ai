"""Review output and submission-boundary tests with toy fixture evidence."""

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "week-10/src"))
sys.path.insert(0, str(ROOT / "week-11/src"))

from leadloom_integration.criteria import initial_criteria, set_criterion
from leadloom_integration.review import (
    LINKS, browser_checklist, build_gaps, final_criteria, narrative_markdown, review_html,
)
from leadloom_integration.review_package import (
    FILES, MANIFEST, create_review_zip, validate_private_boundary,
)
from leadloom_fpr.submission import sha256


def fixture():
    # Toy fixture only; these values are not project performance.
    return {
        "frozen_model": {
            "cohort_counts": {"training": 6, "validation": 3, "test": 4},
            "historical_test": {"roc_auc": 0.8, "fpr": 0.2, "fpr_margin_percentage_points": 5,
                                "precision": 0.5, "recall": 0.5, "specificity": 0.8,
                                "tn": 4, "fp": 1, "fn": 1, "tp": 1, "converted": 2},
            "new_leads_predicted_only": {"records": 10, "priority_counts": {"High": 2, "Medium": 3, "Low": 5}},
        },
        "business_narrative": {
            "historical_observed": {"leads": 13, "converted": 4, "conversion_rate": 4/13},
            "industry_summary": [{"industry": "Toy", "leads": 10, "mean_score": 50, "high_priority": 2}],
            "industry_cohorts": [{"name": "All industries", "leads": 10, "mean_score": 50,
                                  "priority_counts": {"High": 2, "Medium": 3, "Low": 5}}],
        },
        "feature_importance": {"permutation_importance": [
            {"feature": "toy_feature", "mean_auc_drop": 0.125, "std_auc_drop": 0.01, "repeats": 10}
        ]},
    }


def completed_rows():
    rows = initial_criteria()
    for row in rows:
        set_criterion(rows, row["id"], "MET", "Toy result")
    return rows


class ReviewTests(unittest.TestCase):
    def test_final_table_requires_real_notebook(self):
        rows = completed_rows()
        with self.assertRaises(ValueError):
            final_criteria(rows, {"executed": False, "error_outputs": 0})
        updated = final_criteria(rows, {"executed": True, "code_cells": 3, "error_outputs": 0})
        self.assertEqual(len(updated), 5)
        self.assertTrue(all(row["status"] == "MET" for row in updated))
        self.assertTrue(all(path in FILES for paths in LINKS.values() for path in paths))

    def test_gap_status_is_not_fabricated(self):
        gaps = build_gaps(fixture(), {"executed": True, "error_outputs": 0})
        self.assertEqual([g["status"] for g in gaps], ["CLOSED", "PARTLY CLOSED", "PARTLY CLOSED"])
        self.assertIn("real reviewer responses", gaps[1]["remaining_action"])
        self.assertIn("before deployment", gaps[2]["remaining_action"])

    def test_business_narrative_contains_limitations(self):
        note = narrative_markdown(fixture())
        self.assertIn("20.0000%", note)
        self.assertIn("not causal", note)
        self.assertIn("no conversion labels", note)
        self.assertIn("hypotheses", note)

    def test_browser_checklist_preserves_pending_status(self):
        output = browser_checklist(fixture())
        self.assertIn("pending actual manual evidence", output)
        self.assertIn("| All industries | 10 | 2 | 50.0 | |", output)

    def test_review_html_links_and_no_unresolved_tokens(self):
        notebook = {"executed": True, "error_outputs": 0, "code_cells": 3}
        output = review_html(fixture(), final_criteria(completed_rows(), notebook),
                             build_gaps(fixture(), notebook), {"regression_tests_passed": 12})
        self.assertIn("5/5", output)
        self.assertIn("local-only", output)
        self.assertIn("PARTLY CLOSED", output)
        self.assertNotIn("{{", output)

    def test_private_boundary(self):
        with self.assertRaises(ValueError):
            validate_private_boundary("artifacts/crm_lead_scores.csv", b"", set())
        with self.assertRaises(ValueError):
            validate_private_boundary("week-11/reports/report.html", b"<p>TESTLEAD-001</p>", {b"TESTLEAD-001"})
        validate_private_boundary("week-11/reports/report.html", b"Aggregate-only result", {b"TESTLEAD-001"})

    def test_verified_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for path in FILES:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("toy test fixture only", encoding="utf-8")
            archive = create_review_zip(root, set())
            self.assertTrue(archive["verified"])
            self.assertTrue(archive["row_level_data_excluded"])
            with zipfile.ZipFile(root / archive["path"]) as z:
                self.assertEqual(set(z.namelist()), {*FILES, MANIFEST})
                self.assertIsNone(z.testzip())
                manifest = json.loads(z.read(MANIFEST))
                for item in manifest["files"]:
                    self.assertEqual(item["sha256"], sha256(z.read(item["path"])))


if __name__ == "__main__":
    unittest.main()
