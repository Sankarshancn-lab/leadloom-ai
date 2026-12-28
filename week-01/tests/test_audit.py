"""Week 1 checks against the generated inventory evidence."""
import json
import unittest
from pathlib import Path

REPORT = json.loads((Path(__file__).resolve().parents[1] / "reports" /
                     "data_inventory.json").read_text(encoding="utf-8"))


class InventoryTests(unittest.TestCase):
    def test_all_sources(self):
        self.assertEqual(len(REPORT["inventory"]), 5)

    def test_expected_row_counts(self):
        for name, expected in {
            "p207_leads.csv": 12000, "p207_new_leads_to_score.csv": 5000,
            "da_b2b_orders.csv": 600, "da_customer_profiles.csv": 200,
            "da_product_catalogue.csv": 50,
        }.items():
            self.assertEqual(REPORT["inventory"][name]["rows"], expected)

    def test_completeness(self):
        for source in REPORT["inventory"].values():
            self.assertEqual(sum(source["missing_by_column"].values()), 0)

    def test_unique_keys_and_rows(self):
        for source in REPORT["inventory"].values():
            self.assertEqual(source["duplicate_keys"], 0)
            self.assertEqual(source["duplicate_rows"], 0)

    def test_scoring_contract(self):
        checks = REPORT["project_checks"]
        self.assertEqual(checks["overlapping_lead_ids"], 0)
        self.assertTrue(checks["matching_feature_schema"])
        self.assertTrue(all(not v for v in checks["new_unseen_categories"].values()))

    def test_label_and_date_coverage(self):
        checks = REPORT["project_checks"]
        self.assertEqual(checks["label_counts"], {"0": 7227, "1": 4773})
        self.assertEqual(checks["distinct_historical_dates"], 365)
        self.assertEqual(len(checks["historical_month_counts"]), 12)


if __name__ == "__main__":
    unittest.main()
