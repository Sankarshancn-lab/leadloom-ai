"""Verify Week 5 feature importance and generate deep-dive evidence."""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
sys.path[:0] = [str(ROOT / "src"), str(PARENT / "week-04/src"), str(PARENT / "week-05/src")]
from leadloom_ml.model import load_verified_model, digest  # noqa: E402
from leadloom_validation.deep_dive import deep_dive  # noqa: E402

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", type=Path, default=PARENT / "data/processed/leadloom.sqlite")
    p.add_argument("--artifact", type=Path, default=PARENT / "artifacts/leadloom_logistic.joblib")
    p.add_argument("--model-report", type=Path, default=PARENT / "week-04/reports/model_metrics.json")
    p.add_argument("--importance", type=Path, default=PARENT / "week-05/reports/feature_importance.json")
    p.add_argument("--raw-history", type=Path, default=PARENT / "data/raw/p207_leads.csv")
    p.add_argument("--output", type=Path, default=ROOT / "reports")
    a = p.parse_args()
    model, report = load_verified_model(a.artifact, a.model_report, a.database)
    if digest(a.raw_history) != report["source_hashes"][a.raw_history.name]:
        raise ValueError("Historical source changed since Week 4")
    importance = json.loads(a.importance.read_text(encoding="utf-8"))
    if importance["model_sha256"] != report["model_sha256"]:
        raise ValueError("Week 5 explanation belongs to a different model")
    result = deep_dive(model, a.database, a.raw_history, importance)
    result["model_sha256"] = report["model_sha256"]
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output / "deep_dive.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for name, records in [("acceptance_checklist", result["acceptance_checklist"]),
                          ("validation_industry_segments", result["validation_industry_segments"])]:
        with (a.output / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0])); writer.writeheader(); writer.writerows(records)
    print("Acceptance checks:", json.dumps(result["acceptance_checklist"], indent=2))
    print("Static-only sensitivity:", json.dumps(result["sensitivity"], indent=2))
    if not result["all_checks_met"]:
        raise SystemExit("Feature importance verification failed")

if __name__ == "__main__":
    main()
