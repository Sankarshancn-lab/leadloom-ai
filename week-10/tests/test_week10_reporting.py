"""Independent report and packaging checks using toy fixture data only."""

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from leadloom_fpr.metrics import evaluate_fixed_threshold  # noqa: E402
from leadloom_fpr.reporting import (  # noqa: E402
    insights_markdown, render_html, validate_evidence,
)
from leadloom_fpr.submission import (  # noqa: E402
    MANIFEST, PACKAGE_FILES, SIZE_LIMIT, create_submission, sha256,
)


def fixture() -> dict:
    # These deliberately tiny historical vectors and hypothetical new-batch bins
    # are for tests only. They are not the project's actual performance.
    t = evaluate_fixed_threshold([0, 0, 0, 0, 0, 1, 1], [0.1, 0.2, 0.3, 0.4, 0.7, 0.8, 0.4])
    v = evaluate_fixed_threshold([0, 0, 1, 1], [0.1, 0.3, 0.8, 0.9])
    flags = (
        "no_retraining", "no_test_threshold_tuning", "protected_inputs_unchanged",
        "historical_raw_sql_reconciled", "cohort_ids_disjoint", "cohort_dates_chronological",
        "model_parameters_verified", "week04_test_and_validation_metrics_reconciled",
    )
    bins = [500] * 10
    return {
        "status": "PASS",
        "methodology": dict.fromkeys(flags, True),
        "cohort_counts": {"test": t["records"], "validation": v["records"]},
        "historical_test": t,
        "historical_validation": v,
        "acceptance": {"test_fpr_below_0_25_at_score_60": True, "test_auc_at_least_0_72": True},
        "new_leads_predicted_only": {
            "records": 5000, "unique_ids": 5000,
            "priority_counts": {"High": 2000, "Medium": 1000, "Low": 2000},
            "score_distribution": [{"label": str(i), "count": count} for i, count in enumerate(bins)],
            "score_min": 1.0, "score_mean": 50.0, "score_max": 98.0,
            "classification_metrics_applicable": False,
            "export_reconciled_to_frozen_model": True,
        },
    }


class ReportingTests(unittest.TestCase):
    def test_valid_aggregate_contract(self):
        validate_evidence(fixture())

    def test_bad_fpr_or_limit_is_rejected(self):
        for key, value in (("fpr", 0.25), ("fpr_limit", 0.30), ("score_threshold", 40)):
            evidence = fixture()
            evidence["historical_test"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_evidence(evidence)

    def test_new_cohort_cannot_claim_classification_quality(self):
        for key, value in (("fpr", 0.1), ("roc_auc", 0.8), ("classification_metrics_applicable", True)):
            evidence = fixture()
            evidence["new_leads_predicted_only"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_evidence(evidence)

    def test_histogram_and_priority_totals(self):
        evidence = fixture()
        evidence["new_leads_predicted_only"]["priority_counts"]["High"] -= 1
        evidence["new_leads_predicted_only"]["priority_counts"]["Low"] += 1
        with self.assertRaises(ValueError):
            validate_evidence(evidence)

    def test_report_labels_reconciled_values_and_limitations(self):
        evidence = fixture()
        output = render_html(evidence)
        self.assertIn("20.00%", output)
        self.assertIn("2,000", output)
        self.assertIn("non-converters", output)
        self.assertIn("unlabelled", output)
        self.assertIn("<title>LeadLoom AI", output)
        self.assertNotIn("{{", output)
        note = insights_markdown(evidence)
        self.assertIn("20.0000%", note)
        self.assertIn("no observed outcomes", note)
        self.assertIn("hypotheses", note)

    def test_failed_evidence_is_not_published(self):
        evidence = fixture()
        evidence["status"] = "FAIL"
        with self.assertRaises(ValueError):
            render_html(evidence)


class SubmissionTests(unittest.TestCase):
    def test_manifest_crc_and_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in PACKAGE_FILES:
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b"unit-test fixture; not project evidence")
            private = root / "artifacts" / "crm_lead_scores.csv"
            private.parent.mkdir()
            private.write_text("private fixture", encoding="utf-8")
            result = create_submission(root)
            self.assertTrue(result["verified"])
            self.assertLess(result["bytes"], SIZE_LIMIT)
            with zipfile.ZipFile(root / result["path"]) as archive:
                self.assertEqual(set(archive.namelist()), {*PACKAGE_FILES, MANIFEST})
                self.assertNotIn("artifacts/crm_lead_scores.csv", archive.namelist())
                self.assertIsNone(archive.testzip())
                manifest = json.loads(archive.read(MANIFEST))
                for row in manifest["files"]:
                    self.assertEqual(row["sha256"], sha256(archive.read(row["path"])))

    def test_missing_submission_file_blocks_package(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(ValueError):
            create_submission(Path(folder))


if __name__ == "__main__":
    unittest.main()
