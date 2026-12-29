"""Python tests for aggregate filter contract, ROC, and safe template rendering."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for week in (10, 11, 12):
    sys.path.insert(0, str(ROOT / f"week-{week:02d}/src"))

from leadloom_final.data import aggregate, build_filters, partition, priority, validate_roc
from leadloom_final.render import render_page, safe_json
from leadloom_integration.aggregates import group_summary, score_cohort


class DashboardTests(unittest.TestCase):
    def test_threshold_and_bins(self):
        rows = [{"lead_score": str(v), "priority": priority(v)} for v in (0, 39.99, 40, 59.999, 60, 100)]
        view = aggregate(rows)
        self.assertEqual(view["priority_counts"], {"High": 2, "Medium": 2, "Low": 2})
        self.assertEqual(view["score_bins"][9], 1)
        self.assertEqual(sum(view["score_bins"][6:]), 2)

    def test_bad_probability_and_priority(self):
        with self.assertRaises(ValueError):
            priority(float("nan"))
        with self.assertRaises(ValueError):
            aggregate([{"lead_score": "60", "priority": "Low"}])

    def test_small_group_score_mean_is_suppressed(self):
        self.assertIsNone(aggregate([{"lead_score": "70", "priority": "High"}])["mean_score"])
        self.assertEqual(aggregate([])["leads"], 0)

    def test_partition_all_priority_cohorts(self):
        rows = [{"lead_score": "70", "priority": "High"} for _ in range(10)]
        views = partition(rows)
        self.assertEqual(views["High"]["mean_score"], 70)
        self.assertEqual(views["Low"]["leads"], 0)
        self.assertEqual(views["All"], views["High"])

    def test_filter_cube_reconciles_all_dimensions(self):
        # Toy data, enough records for privacy-safe means.
        rows = [{"lead_score": str(s), "priority": priority(s), "industry": "Toy",
                 "company_size": "Small", "enquiry_type": "Example"}
                for s in ([20]*10+[50]*10+[80]*10)]
        old = {f"{key}_summary": group_summary(rows, key) for key in ("industry","company_size","enquiry_type")}
        old["scoring_predicted"] = score_cohort("All industries", rows)
        old["industry_cohorts"] = [score_cohort("Toy", rows)]
        result = build_filters(rows, old)
        self.assertEqual(result["overall"]["All"]["leads"], 30)
        self.assertEqual(result["dimensions"]["industry"]["groups"][0]["views"]["High"]["leads"], 10)

    def test_roc_area_and_monotonicity(self):
        self.assertEqual(validate_roc([[0.,0.],[0.,1.],[1.,1.]],1.0),1.0)
        with self.assertRaises(ValueError):
            validate_roc([[0.,0.],[0.9,0.8],[0.8,0.9],[1.,1.]],0.5)

    def test_safe_script_json(self):
        result = safe_json({"name": "</script><img src=x>"})
        self.assertNotIn("</script>", result)
        self.assertIn("\\u003c", result)

    def test_html_render_and_identifier_protection(self):
        page = render_page(ROOT, {"sample": "toy"}, {"PRIVATE-001"})
        self.assertIn("application/json", page)
        self.assertNotIn("@@DATA@@", page)
        self.assertIn("model assurance", page.lower())
        with self.assertRaises(ValueError):
            render_page(ROOT, {"sample": "PRIVATE-001"}, {"PRIVATE-001"})


if __name__ == "__main__":
    unittest.main()
