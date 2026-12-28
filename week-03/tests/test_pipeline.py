"""Unit and integration tests for Week 3 pipeline and saved evidence."""

import csv
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from leadloom_pipeline.ingest import HISTORY_FIELDS, NEW_FIELDS, build_database, parse_record
from leadloom_pipeline.metrics import calculate_metrics, constant_baseline, rate


def row(lead_id, created=None, label=None):
    data = dict(zip(NEW_FIELDS, [lead_id, "Retail", "Small", "Bulk quote", "5.2", "1", "4"]))
    if created is not None:
        data.update(created_date=created, converted=str(label))
    return data


def write_fixture(directory):
    history = [row("a", "2026-01-01", 0), row("b", "2026-07-01", 1),
               row("c", "2026-08-01", 0), row("d", "2026-09-30", 1),
               row("e", "2026-10-01", 1)]
    for name, fields, rows in [("p207_leads.csv", HISTORY_FIELDS, history),
                               ("p207_new_leads_to_score.csv", NEW_FIELDS, [row("n")])]:
        with (directory / name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)


class PipelineTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_record(row("n"), False)[-3:], (5.2, 1, 4))

    def test_invalid_numeric(self):
        for invalid in ("nan", "-1", "inf"):
            with self.assertRaises(ValueError):
                parse_record({**row("n"), "response_time_hours": invalid}, False)

    def test_invalid_target_and_date(self):
        with self.assertRaises(ValueError):
            parse_record(row("a", "2026-01-01", 2), True)
        with self.assertRaises(ValueError):
            parse_record(row("a", "2027-01-01", 1), True)

    def test_constant_baseline(self):
        b = constant_baseline(4, 10, 3, 10)
        self.assertEqual(b["roc_auc"], 0.5)
        self.assertEqual(b["recall"], 0)
        self.assertEqual(b["fpr"], 0)
        self.assertIsNone(b["precision"])
        self.assertIsNone(rate(0, 0))

    def test_positive_baseline_at_threshold(self):
        b = constant_baseline(6, 10, 3, 10)
        self.assertEqual(b["fpr"], 1)
        self.assertEqual(b["recall"], 1)

    def test_repeatable_ingestion_and_metrics(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            write_fixture(folder)
            db = folder / "output.sqlite"
            first = build_database(folder, db)
            second = build_database(folder, db)
            self.assertEqual(first, second)
            self.assertEqual(first["row_counts"]["training_leads"], 2)
            self.assertEqual(first["row_counts"]["validation_leads"], 2)
            self.assertEqual(first["row_counts"]["test_leads"], 1)
            self.assertEqual(calculate_metrics(db)["historical_kpis"]["converted"], 3)
            con = sqlite3.connect(db)
            try:
                self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            finally:
                con.close()

    def test_failure_preserves_existing_database(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            write_fixture(folder)
            db = folder / "output.sqlite"
            build_database(folder, db)
            digest = db.read_bytes()
            with (folder / "p207_new_leads_to_score.csv").open("a", encoding="utf-8") as file:
                file.write("a,Retail,Small,Bulk quote,5,1,2\n")
            with self.assertRaises(ValueError):
                build_database(folder, db)
            self.assertEqual(db.read_bytes(), digest)


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((ROOT / "reports/pipeline_manifest.json").read_text())
        cls.metrics = json.loads((ROOT / "reports/baseline_metrics.json").read_text())

    def test_expected_counts(self):
        self.assertEqual(self.manifest["row_counts"], {
            "historical_leads": 12000, "new_leads": 5000, "training_leads": 7960,
            "validation_leads": 2022, "test_leads": 2018})

    def test_baseline_reconciliation(self):
        kpi = self.metrics["historical_kpis"]
        self.assertEqual(kpi["converted"], 4773)
        self.assertEqual(kpi["not_converted"], 7227)
        self.assertAlmostEqual(kpi["conversion_rate"], 4773 / 12000)
        self.assertEqual(sum(r["leads"] for r in self.metrics["monthly_leads"]), 12000)

    def test_training_segments(self):
        self.assertEqual(sum(r["leads"] for r in self.metrics["training_industry"]), 7960)
        self.assertEqual(sum(r["converted"] for r in self.metrics["training_industry"]), 3175)

    def test_baseline_is_validation_not_test(self):
        b = self.metrics["constant_baseline"]
        self.assertEqual(b["evaluation_split"], "validation")
        self.assertEqual(sum(b[key] for key in ("tn", "tp", "fp", "fn")), 2022)
        self.assertEqual(b["roc_auc"], 0.5)


if __name__ == "__main__":
    unittest.main()
