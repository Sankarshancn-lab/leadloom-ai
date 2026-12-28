"""Generate Week 5 feature importance and scoring-data quality evidence."""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
sys.path[:0] = [str(ROOT / "src"), str(PARENT / "week-04/src")]
from leadloom_ml.model import load_verified_model, digest  # noqa: E402
from leadloom_importance.importance import analyze  # noqa: E402

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", type=Path, default=PARENT / "data/processed/leadloom.sqlite")
    p.add_argument("--artifact", type=Path, default=PARENT / "artifacts/leadloom_logistic.joblib")
    p.add_argument("--model-report", type=Path, default=PARENT / "week-04/reports/model_metrics.json")
    p.add_argument("--new-leads", type=Path, default=PARENT / "data/raw/p207_new_leads_to_score.csv")
    p.add_argument("--output", type=Path, default=ROOT / "reports")
    a = p.parse_args()
    model, report = load_verified_model(a.artifact, a.model_report, a.database)
    if digest(a.new_leads) != report["source_hashes"][a.new_leads.name]:
        raise ValueError("Scoring file changed since Week 4")
    result = analyze(model, a.database, a.new_leads)
    result["model_sha256"] = report["model_sha256"]
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output / "feature_importance.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for name, records in [("coefficients", result["coefficients"]),
                          ("permutation_importance", result["permutation_importance"])]:
        with (a.output / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    print("Feature rankings:", json.dumps(result["permutation_importance"], indent=2))
    print("New lead quality:", json.dumps(result["new_lead_quality"], indent=2))

if __name__ == "__main__":
    main()
