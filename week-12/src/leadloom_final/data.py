"""Build verified aggregate-only filter cohorts and fixed historical evidence."""

import csv
import math
from collections import Counter
from pathlib import Path

from leadloom_integration.aggregates import compare, read_csv
from leadloom_integration.review import read_json, require_m3
from leadloom_fpr.submission import sha256

PRIORITIES = ("High", "Medium", "Low")
DIMENSIONS = {"industry": "Industry", "company_size": "Company size", "enquiry_type": "Enquiry type"}
MIN_MEAN_COUNT = 10


def priority(score: float) -> str:
    if not math.isfinite(score) or not 0 <= score <= 100:
        raise ValueError("Lead score outside finite 0–100 range")
    return "High" if score >= 60 else "Medium" if score >= 40 else "Low"


def aggregate(rows: list[dict]) -> dict:
    scores = [float(row["lead_score"]) for row in rows]
    counts = Counter()
    bins = [0] * 10
    for row, score in zip(rows, scores):
        expected = priority(score)
        if row["priority"] != expected:
            raise ValueError("CRM priority and score do not agree")
        counts[expected] += 1
        bins[min(int(score // 10), 9)] += 1
    n = len(rows)
    return {
        "leads": n,
        "mean_score": math.fsum(scores) / n if n >= MIN_MEAN_COUNT else None,
        "priority_counts": {key: counts[key] for key in PRIORITIES},
        "score_bins": bins,
    }


def partition(rows: list[dict]) -> dict:
    """Expose aggregate-only all-priority and single-priority views."""
    values = {"All": aggregate(rows)}
    values.update({p: aggregate([row for row in rows if row["priority"] == p]) for p in PRIORITIES})
    all_view = values["All"]
    if sum(values[p]["leads"] for p in PRIORITIES) != all_view["leads"]:
        raise ValueError("Priority partition does not reconcile")
    if any(sum(values[p]["score_bins"][i] for p in PRIORITIES) != count
           for i, count in enumerate(all_view["score_bins"])):
        raise ValueError("Priority histogram does not reconcile")
    return values


def build_filters(rows: list[dict], narrative: dict) -> dict:
    overall = partition(rows)
    headline = narrative["scoring_predicted"]
    compare(overall["All"]["leads"], headline["leads"], "overall lead count")
    compare(overall["All"]["mean_score"], headline["mean_score"], "overall average score")
    compare(overall["All"]["priority_counts"], headline["priority_counts"], "overall priorities")
    compare(overall["All"]["score_bins"], [b["count"] for b in headline["score_bins"]], "overall score bins")
    dimensions = {}
    for field, label in DIMENSIONS.items():
        groups = []
        for name in sorted({row[field] for row in rows}):
            groups.append({"name": name, "views": partition([row for row in rows if row[field] == name])})
        expected = {row[field]: row for row in narrative[f"{field}_summary"]}
        if {group["name"] for group in groups} != set(expected):
            raise ValueError(f"{field} segments differ from verified narrative")
        for group in groups:
            view = group["views"]["All"]
            old = expected[group["name"]]
            compare(view["leads"], old["leads"], f"{field} count")
            compare(view["mean_score"], old["mean_score"], f"{field} mean")
            compare(view["priority_counts"]["High"], old["high_priority"], f"{field} high count")
        for p in ("All", *PRIORITIES):
            if sum(group["views"][p]["leads"] for group in groups) != overall[p]["leads"]:
                raise ValueError(f"{field} count does not partition the batch")
            for i in range(10):
                if sum(group["views"][p]["score_bins"][i] for group in groups) != overall[p]["score_bins"][i]:
                    raise ValueError(f"{field} bins do not partition the batch")
        dimensions[field] = {"label": label, "groups": groups}
    for group in dimensions["industry"]["groups"]:
        old = next(row for row in narrative["industry_cohorts"] if row["name"] == group["name"])
        compare(group["views"]["All"]["priority_counts"], old["priority_counts"], "industry priority composition")
        compare(group["views"]["All"]["score_bins"], [b["count"] for b in old["score_bins"]], "industry histogram")
    return {"overall": overall, "dimensions": dimensions, "priorities": ["All", *PRIORITIES]}


def validate_roc(points: list[list[float]], expected_auc: float) -> float:
    if len(points) < 2 or points[0] != [0.0, 0.0] or points[-1] != [1.0, 1.0]:
        raise ValueError("ROC endpoints are invalid")
    if any(not math.isfinite(v) or not 0 <= v <= 1 for pair in points for v in pair):
        raise ValueError("ROC coordinates are invalid")
    if any(b[0] < a[0] or b[1] < a[1] for a, b in zip(points, points[1:])):
        raise ValueError("ROC coordinates not monotonic")
    auc = math.fsum((b[0]-a[0]) * (a[1]+b[1])/2 for a, b in zip(points, points[1:]))
    compare(auc, expected_auc, "integrated ROC-AUC")
    return auc


def read_roc(path: Path, expected_auc: float) -> list[list[float]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        points = [[float(row["false_positive_rate"]), float(row["true_positive_rate"])]
                  for row in csv.DictReader(file)]
    validate_roc(points, expected_auc)
    return points


def verify_m4(root: Path) -> dict:
    status = read_json(root / "week-11/reports/week11_m4_status.json")
    if status["status"] != "PASS" or status["official_technical_criteria_met"] != 5:
        raise ValueError("Week 11 M4 has not passed")
    if not status["consolidated_notebook"]["executed"] or status["consolidated_notebook"]["error_outputs"]:
        raise ValueError("Week 11 consolidated notebook is not verified")
    package = root / "submissions/LeadLoom_AI_Week_11.zip"
    if not status["submission"]["verified"] or package.stat().st_size != status["submission"]["bytes"]:
        raise ValueError("Week 11 submission size no longer matches")
    if sha256(package.read_bytes()) != status["submission"]["zip_sha256"]:
        raise ValueError("Week 11 submission hash changed")
    return status


def build_dashboard_payload(root: Path) -> tuple[dict, set[str]]:
    evidence, _, m3 = require_m3(root)
    m4 = verify_m4(root)
    crm = read_csv(root / "artifacts/crm_lead_scores.csv")
    if len(crm) != 5000 or len({r["lead_id"] for r in crm}) != 5000:
        raise ValueError("CRM cohort count or identifiers invalid")
    scoring = build_filters(crm, evidence["business_narrative"])
    frozen = evidence["frozen_model"]
    t = frozen["historical_test"]
    roc = read_roc(root / "week-04/reports/roc_curve.csv", t["roc_auc"])
    criteria = read_json(root / "week-11/reports/final_criteria_to_evidence.json")
    if len(criteria) != 5 or any(row["status"] != "MET" for row in criteria):
        raise ValueError("Final criteria are not all verified")
    payload = {
        "scoring": scoring,
        "historical": {
            "baseline": evidence["business_narrative"]["historical_observed"],
            "cohort_counts": frozen["cohort_counts"],
            "test": t,
            "validation_fpr": frozen["historical_validation"]["fpr"],
            "roc_points": roc,
        },
        "importance": evidence["feature_importance"]["permutation_importance"],
        "criteria": [{"criterion": row["criterion"], "status": row["status"]} for row in criteria],
        "quality": {
            "records": evidence["feature_importance"]["new_lead_quality"]["records"],
            "duplicate_ids": evidence["feature_importance"]["new_lead_quality"]["duplicate_ids"],
            "missing_values": sum(evidence["feature_importance"]["new_lead_quality"]["missing_by_column"].values()),
            "unseen_category_levels": sum(len(v) for v in evidence["feature_importance"]["new_lead_quality"]["unseen_categories_vs_training"].values()),
            "m3_regression_tests": m3["regression_tests_passed"],
            "m4_unit_tests": m4["m4_unit_tests_passed"],
            "real_kernel_code_cells": m4["consolidated_notebook"]["code_cells"],
        },
        "review": {"peer": "Pending real feedback", "mentor": "Pending real review",
                   "deployment": "Synthetic data; live outcomes and feature timing unverified"},
    }
    ids = {r["lead_id"] for r in crm}
    ids.update(r["lead_id"] for r in read_csv(root / "data/raw/p207_leads.csv"))
    return payload, ids
