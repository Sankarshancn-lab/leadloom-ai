"""Verify all official criteria using the existing frozen project and tests."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for week in (4, 5, 7, 8, 9, 10, 11):
    sys.path.insert(0, str(ROOT / f"week-{week:02d}" / "src"))

from leadloom_fpr.submission import write_text
from leadloom_integration.aggregates import compare
from leadloom_integration.criteria import criteria_csv, initial_criteria, manifest, set_criterion
from leadloom_integration.regression import run_regression
from leadloom_integration.verification import (
    inspect_notebooks, read_json, verify_dashboard, verify_frozen_model,
    verify_importance, verify_narrative, verify_week10_archive,
)


def save_json(path: Path, data) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=True, allow_nan=False) + "\n")


def progress(stage: str) -> None:
    print(f"\nWeek 11 M3 | {stage}", flush=True)


def main() -> int:
    reports = ROOT / "week-11" / "reports"
    status_path = reports / "week11_m3_status.json"
    rows = initial_criteria()
    evidence = {}
    stage = "Required artifact manifest"
    try:
        progress(stage)
        before = manifest(ROOT)
        save_json(reports / "artifact_manifest.json", {"inputs": before, "row_level_artifacts_local_only": True})
        dictionary = (ROOT / "data/raw/p207_data_dictionary.md").read_text(encoding="utf-8")
        if "synthetic" not in dictionary.lower() or "converted" not in dictionary or "rfq_count" not in dictionary:
            raise ValueError("Expected synthetic data and feature documentation missing")
        evidence["data_dictionary"] = {
            "synthetic_data_confirmed": True,
            "schema_note": "rfq_count is documented as text; existing scoring pipeline validates it as integer.",
            "historical_labels_only": True,
        }

        stage = "Frozen model and CRM reconciliation"
        progress(stage)
        frozen = verify_frozen_model(ROOT)
        evidence["frozen_model"] = frozen
        t = frozen["historical_test"]
        set_criterion(rows, "AUC", "MET", f'{t["roc_auc"]:.9f} on {t["records"]:,} labelled test leads')
        set_criterion(rows, "FPR", "MET", f'{t["fpr"]:.6%} at score 60; strict limit 25%')
        set_criterion(rows, "CRM", "MET", "5,000 unique IDs, exact frozen-model export and rankings reconciled")
        print("Frozen model, held-out metrics and CRM: PASS", flush=True)

        stage = "Feature importance recomputation"
        progress(stage)
        importance = verify_importance(ROOT, frozen)
        evidence["feature_importance"] = importance
        set_criterion(rows, "IMPORTANCE", "MET",
                      f'{importance["coefficient_count"]} encoded coefficients; '
                      f'{importance["permutation_features"]} original features; validation-only permutation and CSVs verified')
        print("Feature coefficients, odds ratios, validation permutation and data profile: PASS", flush=True)

        stage = "Independent business narrative and dashboard"
        progress(stage)
        narrative, identifiers = verify_narrative(ROOT, frozen, importance)
        evidence["business_narrative"] = narrative
        evidence["dashboard"] = verify_dashboard(ROOT, narrative, identifiers)
        print("Historical and scoring aggregates, all industry cohorts and dashboard render: PASS", flush=True)

        stage = "Notebook and Week 10 submission integrity"
        progress(stage)
        evidence["notebooks"] = inspect_notebooks(ROOT)
        evidence["week10_submission"] = verify_week10_archive(ROOT)
        set_criterion(rows, "NOTEBOOK", "MET",
                      "Week 8–9 notebooks structurally valid; Week 10 narrative notebook genuine kernel execution verified")
        print("Notebook structures, Week 10 real execution record, and archive integrity: PASS", flush=True)

        stage = "Regression tests in isolated snapshot"
        progress(stage)
        regression, log = run_regression(ROOT)
        write_text(reports / "regression_test_results.txt", log)
        save_json(reports / "regression_results.json", regression)
        evidence["regression"] = regression
        if any(row["status"] != "PASS" for row in regression):
            raise ValueError("One or more weekly regression suites failed; inspect regression_results.json")

        stage = "Post-execution original artifact integrity"
        progress(stage)
        compare(manifest(ROOT), before, "protected original evidence files")
        evidence["original_inputs_and_prior_evidence_unchanged"] = True
        review = read_json(ROOT / "week-09/reports/week09_status.json")
        evidence["human_review"] = {
            "week09_peer_review_recorded_complete": review.get("peer_review_complete") is True,
            "week11_mentor_review": "Pending genuine external review",
            "browser_filter_interaction": "Pending manual browser verification",
        }
        result = {
            "status": "PASS",
            "criteria_met": sum(row["status"] == "MET" for row in rows),
            "criteria_total": len(rows),
            "historical_test_auc": t["roc_auc"],
            "historical_test_fpr": t["fpr"],
            "score_threshold": t["score_threshold"],
            "crm_records": frozen["new_leads_predicted_only"]["records"],
            "regression_suites_passed": len(regression),
            "regression_tests_passed": sum(suite["passed_tests"] for suite in regression),
            "protected_evidence_unchanged": True,
            "human_review": evidence["human_review"],
            "next": "M4 gap closure, consolidated narrative notebook and authentic mentor review preparation",
        }
        print(f"\nWeek 11 M3: PASS | Official technical criteria {result['criteria_met']}/{result['criteria_total']}")
        print(f"Regression: {result['regression_suites_passed']} suites | {result['regression_tests_passed']} tests passed")
    except Exception as exc:
        result = {"status": "FAIL", "stage": stage, "reason": f"{type(exc).__name__}: {exc}",
                  "criteria_met": sum(row["status"] == "MET" for row in rows), "criteria_total": len(rows)}
        print(f"\nWeek 11 M3: FAIL | {stage}: {exc}", flush=True)

    save_json(reports / "integration_evidence.json", evidence)
    save_json(reports / "criteria_to_evidence.json", rows)
    write_text(reports / "criteria_to_evidence.csv", criteria_csv(rows))
    save_json(status_path, result)
    print(f"Status: {status_path.relative_to(ROOT)}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
