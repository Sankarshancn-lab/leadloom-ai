"""Compare independently calculated aggregate evidence without exposing rows."""

import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

PRIORITIES = ("High", "Medium", "Low")


def compare(actual, expected, path: str = "evidence") -> None:
    """Require matching structure and values; tolerate only numerical roundoff."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or set(actual) != set(expected):
            raise ValueError(f"Evidence key mismatch at {path}")
        for key in expected:
            compare(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            raise ValueError(f"Evidence list mismatch at {path}")
        for i, value in enumerate(expected):
            compare(actual[i], value, f"{path}[{i}]")
    elif isinstance(expected, bool):
        if actual is not expected:
            raise ValueError(f"Evidence flag mismatch at {path}")
    elif isinstance(expected, (int, float)):
        if isinstance(actual, bool) or not isinstance(actual, (int, float)):
            raise ValueError(f"Numerical evidence type mismatch at {path}")
        if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-10):
            raise ValueError(f"Numerical evidence differs at {path}: {actual} versus {expected}")
    elif actual != expected:
        raise ValueError(f"Evidence value differs at {path}")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader)


def validate_csv_table(path: Path, expected: list[dict]) -> None:
    """Verify documented feature tables are the same values as the model report."""
    actual = read_csv(path)
    if len(actual) != len(expected):
        raise ValueError(f"CSV row count differs: {path.name}")
    for row, reference in zip(actual, expected):
        if set(row) != set(reference):
            raise ValueError(f"CSV schema differs: {path.name}")
        converted = {
            key: int(row[key]) if type(value) is int else
                 float(row[key]) if type(value) is float else row[key]
            for key, value in reference.items()
        }
        compare(converted, reference, path.name)


def score_cohort(name: str, rows: list[dict]) -> dict:
    """Aggregate validated CRM scores, never calculate classification metrics."""
    if not rows:
        raise ValueError("Scoring cohort may not be empty")
    scores = [float(row["lead_score"]) for row in rows]
    if any(not math.isfinite(v) or not 0 <= v <= 100 for v in scores):
        raise ValueError("Invalid lead score")
    counts = Counter(row["priority"] for row in rows)
    if set(counts) - set(PRIORITIES):
        raise ValueError("Unexpected priority")
    bins = Counter(min(int(v // 10), 9) for v in scores)
    return {
        "name": name, "leads": len(rows), "mean_score": math.fsum(scores) / len(scores),
        "min_score": min(scores), "max_score": max(scores),
        "priority_counts": {k: counts[k] for k in PRIORITIES},
        "score_bins": [{"label": f"{i*10}–{(i+1)*10}", "count": bins[i]} for i in range(10)],
    }


def group_summary(rows: list[dict], field: str) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    result = []
    for key in sorted(groups):
        summary = score_cohort(key, groups[key])
        result.append({field: key, "leads": summary["leads"], "mean_score": summary["mean_score"],
                       "high_priority": summary["priority_counts"]["High"]})
    return result


def calculate_narrative(history: list[dict], crm: list[dict]) -> dict:
    """Independently reconstruct the Week 8 aggregate business narrative."""
    if len(history) != 12000 or len(crm) != 5000:
        raise ValueError("Unexpected historical or scored lead count")
    converted = sum(int(row["converted"]) for row in history)
    observed = {"leads": len(history), "converted": converted,
                "conversion_rate": converted / len(history)}
    overall = score_cohort("All industries", crm)
    industries = sorted({r["industry"] for r in crm})
    return {
        "historical_observed": observed,
        "raw_reconciliation": observed,
        "scoring_predicted": overall,
        "priority_summary": [
            {"priority": key, "leads": len(selected),
             "mean_score": math.fsum(float(r["lead_score"]) for r in selected) / len(selected)}
            for key in PRIORITIES
            for selected in [[r for r in crm if r["priority"] == key]] if selected
        ],
        "industry_summary": group_summary(crm, "industry"),
        "company_size_summary": group_summary(crm, "company_size"),
        "enquiry_type_summary": group_summary(crm, "enquiry_type"),
        "industry_cohorts": [
            overall, *[score_cohort(key, [r for r in crm if r["industry"] == key]) for key in industries]
        ],
    }
