"""Criteria evidence and explicit local-only artifact classifications."""

import csv
import hashlib
import io
import json
from pathlib import Path

CRITERIA = {
    "AUC": ("Model AUC ≥0.72 on test set", "week-10/reports/frozen_model_validation.json"),
    "IMPORTANCE": ("Feature importance documented", "week-05/reports/feature_importance.json; week-05/reports/coefficients.csv; week-05/reports/permutation_importance.csv"),
    "CRM": ("CRM CSV export generated for 5,000 new leads", "artifacts/crm_lead_scores.csv (local only); week-10/reports/frozen_model_validation.json"),
    "NOTEBOOK": ("Jupyter notebook with business narrative", "week-08/notebooks/week_08_analysis.ipynb; week-09/notebooks/week_09_analysis.ipynb; week-10/notebooks/week_10_analysis.ipynb"),
    "FPR": ("False-positive rate <25% at score 60", "week-10/reports/frozen_model_validation.json; week-10/reports/week_10_evidence.html"),
}
LOCAL_ONLY = (
    "data/raw/p207_leads.csv", "data/raw/p207_new_leads_to_score.csv",
    "data/processed/leadloom.sqlite", "artifacts/leadloom_logistic.joblib",
    "artifacts/crm_lead_scores.csv",
)
AGGREGATE = (
    "data/raw/p207_data_dictionary.md",
    "week-04/reports/model_metrics.json", "week-04/reports/roc_curve.csv",
    "week-05/reports/feature_importance.json", "week-05/reports/coefficients.csv",
    "week-05/reports/permutation_importance.csv", "week-06/reports/deep_dive.json",
    "week-06/reports/acceptance_checklist.csv", "week-07/reports/crm_export_evidence.json",
    "week-08/reports/narrative_metrics.json", "week-08/notebooks/week_08_analysis.ipynb",
    "week-09/reports/dashboard_v1.html", "week-09/templates/dashboard.html",
    "week-09/reports/week09_status.json", "week-09/notebooks/week_09_analysis.ipynb",
    "week-09/docs/peer_review_form.md", "week-10/reports/frozen_model_validation.json",
    "week-10/reports/week_10_evidence.html", "week-10/notebooks/week_10_analysis.ipynb",
    "week-10/docs/insights_note.md", "week-10/reports/week10_m2_status.json",
    "week-10/reports/submission_manifest.json", "submissions/LeadLoom_AI_Week_10.zip",
)


def initial_criteria() -> list[dict]:
    return [{"id": key, "criterion": value[0], "evidence": value[1],
             "status": "PARTLY MET", "result": "Awaiting independent integration check"}
            for key, value in CRITERIA.items()]


def set_criterion(rows: list[dict], key: str, status: str, result: str) -> None:
    if status not in {"MET", "PARTLY MET", "NOT MET"}:
        raise ValueError("Invalid criterion status")
    item = next(row for row in rows if row["id"] == key)
    item.update(status=status, result=result)


def criteria_csv(rows: list[dict]) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=("id", "criterion", "result", "status", "evidence"))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def manifest(root: Path) -> list[dict]:
    result = []
    for access, files in (("LOCAL_ONLY", LOCAL_ONLY), ("EXISTING_EVIDENCE_REVIEW_BEFORE_SHARING", AGGREGATE)):
        for relative in files:
            path = root / relative
            if not path.is_file():
                raise ValueError(f"Required evidence missing: {relative}")
            data = path.read_bytes()
            result.append({"path": relative, "bytes": len(data),
                           "sha256": hashlib.sha256(data).hexdigest(), "access": access})
    return result
