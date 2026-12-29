"""Produce private CRM export and aggregate evidence."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
sys.path[:0] = [str(ROOT / "src"), str(PARENT / "week-04/src")]
from leadloom_crm.scoring import score_batch

def main():
    result = score_batch(PARENT / "data/processed/leadloom.sqlite",
                         PARENT / "data/raw/p207_new_leads_to_score.csv",
                         PARENT / "artifacts/leadloom_logistic.joblib",
                         PARENT / "week-04/reports/model_metrics.json",
                         PARENT / "artifacts/crm_lead_scores.csv")
    output = ROOT / "reports"
    output.mkdir(exist_ok=True)
    (output / "crm_export_evidence.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Week 7 CRM acceptance:", result["acceptance_5000_scored"])
    print("Scored records:", result["records"], "Priority counts:", result["priority_counts"])
    print("Private export:", PARENT / "artifacts/crm_lead_scores.csv")

if __name__ == "__main__":
    main()
