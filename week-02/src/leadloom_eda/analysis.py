"""CSV validation and exploratory aggregations. No third-party dependencies."""

import csv
import hashlib
import math
import statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SOURCES = {
    "p207_leads.csv": "lead_id",
    "p207_new_leads_to_score.csv": "lead_id",
    "da_b2b_orders.csv": "order_id",
    "da_customer_profiles.csv": "Customer_ID",
    "da_product_catalogue.csv": "Product_ID",
}
CATEGORIES = ("industry", "company_size", "enquiry_type")
NUMERIC = ("response_time_hours", "rfq_count", "website_visits")
FEATURES = CATEGORIES + NUMERIC
TRAIN_END = date(2026, 8, 1)


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read a nonempty rectangular file without changing original data."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        rows = list(reader)
    if not fields or len(fields) != len(set(fields)) or not rows:
        raise ValueError(f"Empty data or duplicate headers: {path.name}")
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"Malformed CSV: {path.name}")
    return fields, rows


def infer_type(values: list[str]) -> str:
    """Infer logical types from nonblank values, not a database schema."""

    def parses(converter):
        try:
            return all(converter(value) is not None for value in values)
        except (ValueError, OverflowError):
            return False

    if not values:
        return "empty"
    if parses(int):
        return "integer"
    if parses(float) and all(math.isfinite(float(v)) for v in values):
        return "number"
    if parses(date.fromisoformat):
        return "date"
    return "text"


def profile(path: Path, key: str, fields: list[str], rows: list[dict]) -> dict:
    """Return source metadata and column-level completeness."""
    if key not in fields:
        raise ValueError(f"Missing key {key} in {path.name}")
    return {
        "rows": len(rows),
        "columns": len(fields),
        "key": key,
        "duplicate_keys": len(rows) - len({r[key] for r in rows}),
        "duplicate_rows": len(rows) - len({tuple(r[f] for f in fields) for r in rows}),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "fields": [
            {
                "column": field,
                "dtype": infer_type([r[field] for r in rows if r[field].strip()]),
                "null_count": sum(not r[field].strip() for r in rows),
                "unique_nonblank": len({r[field] for r in rows if r[field].strip()}),
            }
            for field in fields
        ],
    }


def parse_leads(fields: list[str], rows: list[dict], historical: bool) -> list[dict]:
    """Validate the P207 scoring contract and produce typed copies."""
    expected = {"lead_id", *FEATURES}
    if historical:
        expected.update(("created_date", "converted"))
    if set(fields) != expected:
        raise ValueError(f"Unexpected lead schema: {sorted(set(fields) ^ expected)}")
    seen = set()
    typed = []
    for raw in rows:
        if any(not raw[f].strip() for f in fields):
            raise ValueError("Missing value in required lead field")
        row = dict(raw)
        lead_id = row["lead_id"]
        if lead_id in seen:
            raise ValueError(f"Duplicate lead ID: {lead_id}")
        seen.add(lead_id)
        for field in NUMERIC:
            val = float(row[field]) if field == "response_time_hours" else int(row[field])
            if not math.isfinite(val) or val < 0:
                raise ValueError(f"Invalid {field} for {lead_id}")
            row[field] = val
        if historical:
            row["created_date"] = date.fromisoformat(row["created_date"])
            row["converted"] = int(row["converted"])
            if row["converted"] not in (0, 1):
                raise ValueError("Target must be binary")
        typed.append(row)
    return typed


def summarize_numbers(values: list) -> dict:
    """Inclusive quartiles and descriptive statistics."""
    q1, median, q3 = statistics.quantiles(values, n=4, method="inclusive") if len(values) > 1 else (values[0],) * 3
    return {
        "count": len(values), "min": min(values), "q1": q1,
        "median": median, "q3": q3, "max": max(values),
        "mean": statistics.mean(values),
        "std_sample": statistics.stdev(values) if len(values) > 1 else None,
        "iqr_outliers": sum(v < q1 - 1.5 * (q3 - q1) or v > q3 + 1.5 * (q3 - q1) for v in values),
    }


def response_band(value: float) -> str:
    if value <= 6:
        return "0–6 hours"
    if value <= 12:
        return ">6–12 hours"
    if value <= 24:
        return ">12–24 hours"
    return ">24 hours"


def visits_band(value: int) -> str:
    if value <= 10:
        return "0–10 visits"
    if value <= 20:
        return "11–20 visits"
    return "21+ visits"


GROUPS = {
    **{field: (lambda row, field=field: row[field]) for field in CATEGORIES},
    "rfq_count": lambda row: row["rfq_count"],
    "response_band": lambda row: response_band(row["response_time_hours"]),
    "visits_band": lambda row: visits_band(row["website_visits"]),
}
BAND_ORDER = {
    "response_band": ["0–6 hours", ">6–12 hours", ">12–24 hours", ">24 hours"],
    "visits_band": ["0–10 visits", "11–20 visits", "21+ visits"],
}


def distribution(rows: list[dict], field: str, outcomes: bool = False) -> list[dict]:
    grouped = defaultdict(list)
    for row in rows:
        grouped[GROUPS[field](row)].append(row)
    keys = BAND_ORDER.get(field, sorted(grouped))
    records = []
    for key in keys:
        group = grouped.get(key, [])
        if not group:
            continue
        record = {"group": str(key), "count": len(group), "share": len(group) / len(rows)}
        if outcomes:
            record["converted"] = sum(row["converted"] for row in group)
            record["conversion_rate"] = record["converted"] / len(group)
        records.append(record)
    return records


def analyze(data_dir: Path) -> dict:
    inventory, raw = {}, {}
    for name, key in SOURCES.items():
        path = data_dir / name
        fields, rows = read_csv(path)
        inventory[name] = profile(path, key, fields, rows)
        raw[name] = (fields, rows)
    history = parse_leads(*raw["p207_leads.csv"], historical=True)
    new = parse_leads(*raw["p207_new_leads_to_score.csv"], historical=False)
    if {r["lead_id"] for r in history} & {r["lead_id"] for r in new}:
        raise ValueError("Overlapping historical and new lead IDs")
    development = [r for r in history if r["created_date"] < TRAIN_END]
    if not development:
        raise ValueError("No rows before training cutoff")
    monthly = Counter(r["created_date"].strftime("%Y-%m") for r in history)
    date_min = min(r["created_date"] for r in history)
    date_max = max(r["created_date"] for r in history)
    return {
        "sources": inventory,
        "dictionary_sha256": hashlib.sha256((data_dir / "p207_data_dictionary.md").read_bytes()).hexdigest(),
        "historical": {"records": len(history), "date_start": str(date_min),
                       "date_end": str(date_max), "monthly_counts": dict(sorted(monthly.items())),
                       "target_counts": dict(Counter(str(r["converted"]) for r in history))},
        "new": {"records": len(new)},
        "development": {"records": len(development), "cutoff_exclusive": str(TRAIN_END),
                        "converted": sum(r["converted"] for r in development)},
        "numeric": {scope: {field: summarize_numbers([r[field] for r in rows]) for field in NUMERIC}
                    for scope, rows in (("historical", history), ("new", new))},
        "distributions": {scope: {field: distribution(rows, field) for field in GROUPS}
                          for scope, rows in (("historical", history), ("new", new))},
        "development_conversion": {field: distribution(development, field, outcomes=True) for field in GROUPS},
        "unseen_new_categories": {field: sorted({r[field] for r in new} - {r[field] for r in history}) for field in CATEGORIES},
    }
