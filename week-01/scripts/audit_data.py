"""Reproducible Week 1 source inventory; Python 3.11+, standard library only."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path

SOURCES = {
    "p207_leads.csv": ("lead_id", "primary training source"),
    "p207_new_leads_to_score.csv": ("lead_id", "primary scoring source"),
    "da_b2b_orders.csv": ("order_id", "supplementary, not joined"),
    "da_customer_profiles.csv": ("Customer_ID", "supplementary, not joined"),
    "da_product_catalogue.csv": ("Product_ID", "supplementary, not joined"),
}
FEATURES = ("industry", "company_size", "enquiry_type", "response_time_hours",
            "rfq_count", "website_visits")


def profile(path, key, role):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames or []
        rows = list(reader)
    if not rows or key not in fields or len(fields) != len(set(fields)):
        raise ValueError(f"Invalid structure: {path.name}")
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError(f"Malformed CSV row: {path.name}")
    counts = Counter(tuple(row[f] for f in fields) for row in rows)
    ids = [row[key] for row in rows]
    result = {
        "role": role, "rows": len(rows), "columns": fields, "key": key,
        "missing_by_column": {f: sum(not row[f].strip() for row in rows) for f in fields},
        "duplicate_rows": len(rows) - len(counts),
        "duplicate_keys": len(ids) - len(set(ids)),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    return result, rows


def audit(data_dir):
    inventory, tables = {}, {}
    for name, (key, role) in SOURCES.items():
        inventory[name], tables[name] = profile(data_dir / name, key, role)
    historical = tables["p207_leads.csv"]
    new = tables["p207_new_leads_to_score.csv"]
    expected_history = {"lead_id", "created_date", "converted", *FEATURES}
    expected_new = {"lead_id", *FEATURES}
    assert set(inventory["p207_leads.csv"]["columns"]) == expected_history
    assert set(inventory["p207_new_leads_to_score.csv"]["columns"]) == expected_new
    dates = [date.fromisoformat(row["created_date"]) for row in historical]
    labels = Counter(int(row["converted"]) for row in historical)
    vectors = [tuple(row[f] for f in FEATURES) for row in historical]
    overlap = len({r["lead_id"] for r in historical} & {r["lead_id"] for r in new})
    report = {
        "inventory": inventory,
        "dictionary": {"name": "p207_data_dictionary.md",
                       "sha256": hashlib.sha256((data_dir / "p207_data_dictionary.md").read_bytes()).hexdigest(),
                       "data_provenance": "Synthetic seeded training data per dictionary"},
        "project_checks": {
            "historical_count": len(historical), "new_count": len(new),
            "historical_min_date": str(min(dates)), "historical_max_date": str(max(dates)),
            "distinct_historical_dates": len(set(dates)),
            "historical_month_counts": dict(sorted(Counter(d.strftime("%Y-%m") for d in dates).items())),
            "label_counts": dict(sorted(labels.items())),
            "conversion_rate": labels[1] / len(historical),
            "overlapping_lead_ids": overlap,
            "repeated_historical_feature_vectors": len(vectors) - len(set(vectors)),
            "matching_feature_schema": True,
            "categorical_values": {f: sorted({r[f] for r in historical}) for f in FEATURES[:3]},
            "new_unseen_categories": {f: sorted({r[f] for r in new} - {r[f] for r in historical}) for f in FEATURES[:3]},
        }
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("reports/data_inventory.json"))
    args = parser.parse_args()
    report = audit(args.data_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Inventory saved: {args.output}")


if __name__ == "__main__":
    main()
