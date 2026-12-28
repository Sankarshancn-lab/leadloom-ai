"""Reconcile raw outcomes, independently reconstruct scores and validate explanations."""

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score

from leadloom_ml.model import FEATURES, make_model, probabilities, read_split, evaluate
from leadloom_importance.importance import coefficient_table, permutation_table


def raw_headlines(path: Path) -> dict:
    """Independently tally two RFQ conversion headlines from raw training-period rows."""
    counts = defaultdict(lambda: [0, 0])
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["created_date"] < "2026-08-01" and row["rfq_count"] in ("0", "7"):
                key = row["rfq_count"]
                counts[key][0] += 1
                counts[key][1] += int(row["converted"])
    return {key: {"records": n, "converted": c, "rate": c / n} for key, (n, c) in sorted(counts.items())}


def sql_headlines(database: Path) -> dict:
    import sqlite3
    con = sqlite3.connect(database)
    try:
        rows = con.execute("SELECT rfq_count, COUNT(*), SUM(converted) FROM training_leads "
                           "WHERE rfq_count IN (0,7) GROUP BY rfq_count ORDER BY rfq_count").fetchall()
        return {str(k): {"records": n, "converted": c, "rate": c / n} for k, n, c in rows}
    finally:
        con.close()


def manual_probability_check(model, X) -> float:
    """Rebuild logit from fitted transform and coefficients, then compare."""
    prep = model.named_steps["preprocessing"]
    clf = model.named_steps["classifier"]
    manual = expit(prep.transform(X) @ clf.coef_[0] + clf.intercept_[0])
    return float(np.max(np.abs(manual - probabilities(model, X))))


def deep_dive(model, database: Path, raw: Path, importance: dict) -> dict:
    _, train_x, train_y = read_split(database, "training")
    _, val_x, val_y = read_split(database, "validation")
    baseline_score = probabilities(model, val_x)
    baseline_auc = float(roc_auc_score(val_y, baseline_score))
    raw_counts, sql_counts = raw_headlines(raw), sql_headlines(database)
    error = manual_probability_check(model, val_x)
    coefficients = coefficient_table(model)
    repeats = permutation_table(model, val_x, val_y)
    stored = {r["feature"]: r for r in importance["permutation_importance"]}
    max_diff = max(abs(row["mean_auc_drop"] - stored[row["feature"]]["mean_auc_drop"]) for row in repeats)
    coeff_diff = max(abs(a["coefficient"] - b["coefficient"]) for a, b in zip(coefficients, importance["coefficients"]))
    # Deep dive: validation-only sensitivity to predictors that may be unavailable at scoring time.
    subset = FEATURES[:3]
    reduced = make_model(subset)
    reduced.fit(train_x[:, :3], train_y)
    reduced_metrics = evaluate(val_y, probabilities(reduced, val_x[:, :3]))
    segments = []
    for industry in sorted(set(val_x[:, 0])):
        selected = val_x[:, 0] == industry
        segment = evaluate(val_y[selected], baseline_score[selected])
        segments.append({"industry": str(industry), **segment})
    quality = importance["new_lead_quality"]
    checks = [
        {"check": "All six original features ranked", "met": set(stored) == set(FEATURES)},
        {"check": "Encoded coefficient count and reference/units match fitted model",
         "met": len(coefficients) == len(importance["coefficients"]) and coeff_diff < 1e-10},
        {"check": "Independent logit reconstruction", "met": error < 1e-10},
        {"check": "Validation permutation reproducible", "met": max_diff < 1e-10},
        {"check": "Two headline RFQ counts reconcile raw-to-SQL", "met": raw_counts == sql_counts and len(raw_counts) == 2},
        {"check": "Scoring batch quality documented", "met": quality["records"] == 5000 and not any(quality["missing_by_column"].values()) and quality["duplicate_ids"] == 0},
        {"check": "Feature timing and limitations documented", "met": bool(importance["limits"])},
    ]
    return {"headline_raw": raw_counts, "headline_sql": sql_counts,
            "headline_reconciliation": raw_counts == sql_counts,
            "max_probability_reconstruction_error": error, "max_coefficient_difference": coeff_diff,
            "max_permutation_difference": max_diff, "validation_auc": baseline_auc,
            "sensitivity": {"full_feature_validation_auc": baseline_auc,
                            "static_only_validation_metrics": reduced_metrics,
                            "static_features": list(subset),
                            "auc_difference": baseline_auc - reduced_metrics["roc_auc"]},
            "validation_industry_segments": segments, "acceptance_checklist": checks,
            "all_checks_met": all(c["met"] for c in checks),
            "scope": "Training raw reconciliation and validation sensitivity only. No changes to frozen model; no final test reuse.",
            "assumptions": "RFQ count, response time and visits must precede prediction. Synthetic data; observational associations; segment sample sizes differ."}
