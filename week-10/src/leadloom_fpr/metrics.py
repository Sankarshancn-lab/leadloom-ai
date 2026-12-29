"""Fixed-threshold metrics; do not select a threshold from test outcomes."""

import math

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    roc_auc_score,
)

THRESHOLD = 0.60
SCORE_THRESHOLD = 60
FPR_LIMIT = 0.25
REFERENCE_KEYS = (
    "records", "converted", "roc_auc", "average_precision", "brier_score",
    "threshold", "accuracy", "precision", "recall", "fpr", "tn", "fp", "fn", "tp",
)


def classify(probabilities) -> np.ndarray:
    """Validate probabilities and apply the required inclusive cutoff."""
    p = np.asarray(probabilities, dtype=float)
    if p.ndim != 1 or not len(p):
        raise ValueError("Expected a nonempty one-dimensional probability vector")
    if not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Probabilities must be finite and in [0, 1]")
    predicted = p >= THRESHOLD
    if not np.array_equal(predicted, 100 * p >= SCORE_THRESHOLD):
        raise ValueError("Probability and unrounded score decisions disagree")
    return predicted


def meets_fpr_target(fpr: float) -> bool:
    """The client limit is strict: equality is not a pass."""
    if not math.isfinite(fpr) or not 0 <= fpr <= 1:
        raise ValueError("FPR must be finite and in [0, 1]")
    return fpr < FPR_LIMIT


def evaluate_fixed_threshold(labels, probabilities) -> dict:
    """Recompute counts independently, then cross-check with scikit-learn."""
    y = np.asarray(labels)
    p = np.asarray(probabilities, dtype=float)
    predicted = classify(p)
    if y.ndim != 1 or y.shape != p.shape or set(y.tolist()) != {0, 1}:
        raise ValueError("Historical evaluation requires both binary classes and matching vectors")

    tn = int(np.count_nonzero((y == 0) & ~predicted))
    fp = int(np.count_nonzero((y == 0) & predicted))
    fn = int(np.count_nonzero((y == 1) & ~predicted))
    tp = int(np.count_nonzero((y == 1) & predicted))
    if (tn, fp, fn, tp) != tuple(confusion_matrix(y, predicted, labels=[0, 1]).ravel()):
        raise ValueError("Independent and scikit-learn confusion matrices disagree")

    actual_negative = tn + fp
    actual_positive = tp + fn
    if not actual_negative or not actual_positive:
        raise ValueError("Both actual negative and positive denominators are required")
    fpr = fp / actual_negative
    predicted_positive = tp + fp
    return {
        "records": len(y),
        "converted": actual_positive,
        "roc_auc": float(roc_auc_score(y, p)),
        "average_precision": float(average_precision_score(y, p)),
        "brier_score": float(brier_score_loss(y, p)),
        "threshold": THRESHOLD,
        "score_threshold": SCORE_THRESHOLD,
        "accuracy": (tn + tp) / len(y),
        "precision": tp / predicted_positive if predicted_positive else 0.0,
        "recall": tp / actual_positive,
        "fpr": fpr,
        "specificity": tn / actual_negative,
        "fnr": fn / actual_positive,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "actual_negative": actual_negative,
        "predicted_positive": predicted_positive,
        "fpr_limit": FPR_LIMIT,
        "fpr_margin_percentage_points": 100 * (FPR_LIMIT - fpr),
        "fpr_acceptance": meets_fpr_target(fpr),
    }


def reconcile_reference(observed: dict, reference: dict) -> None:
    """Fail explicitly if any original evaluation metric has changed."""
    for key in REFERENCE_KEYS:
        if key not in observed or key not in reference:
            raise ValueError(f"Missing comparison metric: {key}")
        if not math.isclose(observed[key], reference[key], rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError(f"Week 4 metric discrepancy: {key}; observed={observed[key]}, reference={reference[key]}")
