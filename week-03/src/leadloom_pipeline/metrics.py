"""SQL-derived business metrics and a constant-probability validation baseline."""

import sqlite3
from pathlib import Path

from .ingest import SQL_DIR

THRESHOLD = 0.60


def rate(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def constant_baseline(train_positive: int, train_count: int,
                      valid_positive: int, valid_count: int) -> dict:
    """No-skill baseline learned from training prevalence; never uses test labels."""
    if not 0 < train_positive < train_count or not 0 < valid_positive < valid_count:
        raise ValueError("Both classes required in training and validation")
    probability = train_positive / train_count
    predicted_positive = probability >= THRESHOLD
    negatives = valid_count - valid_positive
    tp, fp = (valid_positive, negatives) if predicted_positive else (0, 0)
    tn, fn = negatives - fp, valid_positive - tp
    return {
        "method": "constant training prevalence", "training_probability": probability,
        "evaluation_split": "validation", "roc_auc": 0.5,
        "threshold": THRESHOLD, "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "fpr": rate(fp, fp + tn), "recall": rate(tp, tp + fn),
        "precision": rate(tp, tp + fp), "accuracy": rate(tp + tn, valid_count),
        "note": "A constant score has ROC-AUC 0.5 when both validation classes exist. "
                "Zero FPR can coexist with zero recall; this is not a useful classifier.",
    }


def calculate_metrics(database: Path) -> dict:
    con = sqlite3.connect(database)
    con.row_factory = sqlite3.Row
    try:
        kpis = dict(con.execute((SQL_DIR / "baseline.sql").read_text(encoding="utf-8")).fetchone())
        segments = [dict(row) for row in con.execute(
            (SQL_DIR / "segment_baseline.sql").read_text(encoding="utf-8"))]
        training = dict(con.execute("SELECT COUNT(*) AS count, SUM(converted) AS positives FROM training_leads").fetchone())
        validation = dict(con.execute("SELECT COUNT(*) AS count, SUM(converted) AS positives FROM validation_leads").fetchone())
        monthly = [dict(row) for row in con.execute(
            "SELECT substr(created_date, 1, 7) AS month, COUNT(*) AS leads "
            "FROM historical_leads GROUP BY month ORDER BY month")]
        return {"historical_kpis": kpis, "training_industry": segments,
                "monthly_leads": monthly, "training": training, "validation": validation,
                "constant_baseline": constant_baseline(training["positives"], training["count"],
                                                       validation["positives"], validation["count"])}
    finally:
        con.close()
