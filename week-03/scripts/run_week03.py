"""Build local SQLite database, calculate and export baseline evidence."""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from leadloom_pipeline.ingest import build_database  # noqa: E402
from leadloom_pipeline.metrics import calculate_metrics  # noqa: E402


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT.parent / "data" / "raw")
    parser.add_argument("--database", type=Path, default=ROOT.parent / "data" / "processed" / "leadloom.sqlite")
    parser.add_argument("--output", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    manifest = build_database(args.data_dir, args.database)
    result = calculate_metrics(args.database)
    args.output.mkdir(parents=True, exist_ok=True)
    for filename, data in (("pipeline_manifest.json", manifest), ("baseline_metrics.json", result)):
        (args.output / filename).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    write_csv(args.output / "historical_kpis.csv", [result["historical_kpis"]])
    write_csv(args.output / "training_industry.csv", result["training_industry"])
    write_csv(args.output / "monthly_leads.csv", result["monthly_leads"])
    print("PASS: database built and integrity checked")
    print("Row counts:", manifest["row_counts"])
    print("Historical conversion:", format(result["historical_kpis"]["conversion_rate"], ".3%"))
    print("Validation constant baseline AUC:", result["constant_baseline"]["roc_auc"])
    print("Reports:", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
