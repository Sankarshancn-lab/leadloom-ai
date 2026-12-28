"""Explain a frozen logistic model using coefficients and validation permutation."""

import csv
import math
from pathlib import Path

import numpy as np
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score

from leadloom_ml.model import (CATEGORICAL, FEATURES, NUMERIC, SEED, digest,
                               probabilities, read_split)


def coefficient_table(model) -> list[dict]:
    prep = model.named_steps["preprocessing"]
    coefficients = model.named_steps["classifier"].coef_[0]
    encoder = prep.named_transformers_["category"]
    scaler = prep.named_transformers_["numeric"]
    rows, index = [], 0
    for feature, categories, drop in zip(CATEGORICAL, encoder.categories_, encoder.drop_idx_):
        reference = str(categories[drop])
        for i, level in enumerate(categories):
            if i == drop:
                continue
            value = float(coefficients[index])
            rows.append({"feature": feature, "level": str(level), "reference_or_unit": reference,
                         "coefficient": value, "odds_ratio": math.exp(value)})
            index += 1
    for i, feature in enumerate(NUMERIC):
        value = float(coefficients[index])
        rows.append({"feature": feature, "level": "numeric",
                     "reference_or_unit": f"1 training SD ({scaler.scale_[i]:.6g} raw units)",
                     "coefficient": value, "odds_ratio": math.exp(value)})
        index += 1
    if index != len(coefficients):
        raise ValueError("Encoded coefficient count mismatch")
    return rows


def permutation_table(model, X, y, repeats=10) -> list[dict]:
    """Shuffle original input fields (not individual encoded dummy columns)."""
    result = permutation_importance(model, X, y, scoring="roc_auc", n_repeats=repeats,
                                    random_state=SEED, n_jobs=1)
    return sorted([{"feature": feature, "mean_auc_drop": float(result.importances_mean[i]),
                    "std_auc_drop": float(result.importances_std[i]),
                    "repeats": repeats} for i, feature in enumerate(FEATURES)],
                  key=lambda item: item["mean_auc_drop"], reverse=True)


def profile_new(path: Path, training_x) -> dict:
    """Profile the scoring file without outcomes, and compare it to training."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if set(fields) != {"lead_id", *FEATURES} or len(fields) != len(set(fields)):
            raise ValueError("Unexpected scoring schema")
        rows = list(reader)
    expected = len(rows)
    blanks = {field: sum(not r[field].strip() for r in rows) for field in fields}
    duplicate_ids = expected - len({r["lead_id"] for r in rows})
    if any(blanks.values()) or duplicate_ids:
        raise ValueError("Scoring data has missing values or duplicate IDs")
    category = {f: sorted({r[f] for r in rows} - set(training_x[:, i])) for i, f in enumerate(CATEGORICAL)}
    numeric = {}
    for index, f in enumerate(NUMERIC, start=3):
        raw = np.array([float(r[f]) for r in rows])
        if not np.isfinite(raw).all() or np.any(raw < 0):
            raise ValueError(f"Invalid scoring values: {f}")
        train = training_x[:, index].astype(float)
        q1, q3 = np.quantile(train, [0.25, 0.75])
        lower, upper = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        numeric[f] = {"min": float(raw.min()), "max": float(raw.max()),
                      "mean": float(raw.mean()), "train_iqr_lower": float(lower),
                      "train_iqr_upper": float(upper),
                      "iqr_flags": int(((raw < lower) | (raw > upper)).sum())}
    return {"records": expected, "missing_by_column": blanks, "duplicate_ids": duplicate_ids,
            "unseen_categories_vs_training": category, "numeric": numeric,
            "sha256": digest(path), "handling": "No rows imputed, deleted or capped. IQR flags are retained."}


def analyze(model, database: Path, new_path: Path) -> dict:
    _, train_x, _ = read_split(database, "training")
    _, val_x, val_y = read_split(database, "validation")
    coefficients = coefficient_table(model)
    permutation = permutation_table(model, val_x, val_y)
    baseline = float(roc_auc_score(val_y, probabilities(model, val_x)))
    return {"validation_records": len(val_y), "validation_auc": baseline,
            "coefficients": coefficients, "permutation_importance": permutation,
            "new_lead_quality": profile_new(new_path, train_x),
            "method": "Encoded log-odds coefficients and original-feature permutation ROC-AUC drop, validation only.",
            "limits": "Association, not causation; correlated predictors can mask importance. Confirm feature timing."}
