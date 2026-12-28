"""Train/evaluate Week 4 and save machine-readable evidence."""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from leadloom_ml.model import train_and_evaluate  # noqa: E402

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parent = ROOT.parent
    parser.add_argument("--database", type=Path, default=parent / "data/processed/leadloom.sqlite")
    parser.add_argument("--data-dir", type=Path, default=parent / "data/raw")
    parser.add_argument("--manifest", type=Path, default=parent / "week-03/reports/pipeline_manifest.json")
    parser.add_argument("--artifact", type=Path, default=parent / "artifacts/leadloom_logistic.joblib")
    parser.add_argument("--output", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    report, roc = train_and_evaluate(args.database, args.data_dir, args.manifest, args.artifact)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "model_metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with (args.output / "roc_curve.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(roc[0]))
        writer.writeheader()
        writer.writerows(roc)
    print("Week 4 test results:", json.dumps(report["metrics"]["test"], indent=2))
    print("Acceptance:", report["acceptance"])

if __name__ == "__main__":
    main()
