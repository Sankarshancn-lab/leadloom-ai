"""Train a fixed logistic regression model and evaluate chronological cohorts."""

import csv
import hashlib
import json
import sqlite3
from pathlib import Path

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, precision_score, recall_score, roc_auc_score,
                             roc_curve)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

FEATURES = ("industry", "company_size", "enquiry_type",
            "response_time_hours", "rfq_count", "website_visits")
CATEGORICAL = FEATURES[:3]
NUMERIC = FEATURES[3:]
THRESHOLD = 0.60
SEED = 42
VIEWS = {"training": "training_leads", "validation": "validation_leads", "test": "test_leads"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_split(database: Path, split: str):
    """Only project-defined split views; identifiers and dates never enter X."""
    view = VIEWS[split]
    con = sqlite3.connect(database)
    try:
        rows = con.execute(f"SELECT lead_id, {', '.join(FEATURES)}, converted "
                           f"FROM {view} ORDER BY lead_id").fetchall()
    finally:
        con.close()
    if not rows:
        raise ValueError(f"Empty {split} split")
    return ([r[0] for r in rows], np.array([r[1:-1] for r in rows], dtype=object),
            np.array([r[-1] for r in rows], dtype=int))


def verify_sources(database: Path, raw_dir: Path, manifest_path: Path) -> dict:
    """Reconcile database contents back to raw source records and Week 3 hashes."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    con = sqlite3.connect(database)
    try:
        for source, table, historical in [
            ("p207_leads.csv", "historical_leads", True),
            ("p207_new_leads_to_score.csv", "new_leads", False),
        ]:
            path = raw_dir / source
            if digest(path) != manifest["input_sha256"][source]:
                raise ValueError(f"Raw source changed: {source}")
            fields = ("lead_id", "created_date", *FEATURES, "converted") if historical else ("lead_id", *FEATURES)
            with path.open(encoding="utf-8-sig", newline="") as handle:
                raw = list(csv.DictReader(handle))
            records = []
            for r in raw:
                values = (r["industry"], r["company_size"], r["enquiry_type"],
                          float(r["response_time_hours"]), int(r["rfq_count"]), int(r["website_visits"]))
                records.append((r["lead_id"], r["created_date"], *values, int(r["converted"]))
                               if historical else (r["lead_id"], *values))
            records.sort(key=lambda r: r[0])
            actual = con.execute(f"SELECT {', '.join(fields)} FROM {table} ORDER BY lead_id").fetchall()
            if actual != records:
                raise ValueError(f"Database differs from raw input: {source}")
        if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Database integrity check failed")
    finally:
        con.close()
    return {"source_hashes": manifest["input_sha256"], "raw_database_reconciled": True}


def make_model(features=FEATURES) -> Pipeline:
    cat = [i for i, feature in enumerate(features) if feature in CATEGORICAL]
    num = [i for i, feature in enumerate(features) if feature in NUMERIC]
    transformers = []
    if cat:
        transformers.append(("category", OneHotEncoder(drop="first", handle_unknown="ignore",
                                                        sparse_output=False), cat))
    if num:
        transformers.append(("numeric", StandardScaler(), num))
    prep = ColumnTransformer(transformers)
    return Pipeline([("preprocessing", prep),
                     ("classifier", LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000,
                                                         random_state=SEED))])


def probabilities(model: Pipeline, X: np.ndarray) -> np.ndarray:
    positive = list(model.classes_).index(1)
    return model.predict_proba(X)[:, positive]


def evaluate(y, p) -> dict:
    if set(y.tolist()) != {0, 1} or not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Expected two target classes and finite probabilities in [0,1]")
    pred = (p >= THRESHOLD).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "records": len(y), "converted": int(y.sum()), "roc_auc": float(roc_auc_score(y, p)),
        "average_precision": float(average_precision_score(y, p)),
        "brier_score": float(brier_score_loss(y, p)),
        "threshold": THRESHOLD, "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "fpr": float(fp / (fp + tn)), "tn": int(tn), "fp": int(fp),
        "fn": int(fn), "tp": int(tp),
    }


def train_and_evaluate(database: Path, raw_dir: Path, manifest_path: Path, artifact: Path) -> tuple[dict, list]:
    provenance = verify_sources(database, raw_dir, manifest_path)
    cohorts = {split: read_split(database, split) for split in VIEWS}
    ids = [set(cohorts[key][0]) for key in VIEWS]
    if any(ids[i] & ids[j] for i in range(len(ids)) for j in range(i)):
        raise ValueError("Overlapping split IDs")
    _, train_x, train_y = cohorts["training"]
    model = make_model()
    model.fit(train_x, train_y)
    if not np.all(model.named_steps["classifier"].n_iter_ < 1000):
        raise ValueError("Logistic regression did not converge within configured iterations")
    # Freeze the model before looking at held-out test metrics.
    artifact.parent.mkdir(parents=True, exist_ok=True)
    pending = artifact.with_suffix(".tmp")
    joblib.dump(model, pending)
    pending.replace(artifact)
    scores = {}
    for split in ("training", "validation", "test"):
        _, X, y = cohorts[split]
        scores[split] = evaluate(y, probabilities(model, X))
    test_auc = scores["test"]["roc_auc"]
    test_fpr = scores["test"]["fpr"]
    _, test_x, test_y = cohorts["test"]
    fpr, tpr, thresholds = roc_curve(test_y, probabilities(model, test_x))
    roc = [{"false_positive_rate": float(a), "true_positive_rate": float(b),
            "threshold": float(c) if np.isfinite(c) else None} for a, b, c in zip(fpr, tpr, thresholds)]
    report = {"model": "logistic regression", "features": list(FEATURES),
              "parameters": {"C": 1.0, "solver": "lbfgs", "max_iter": 1000, "seed": SEED},
              **provenance, "model_sha256": digest(artifact), "database_sha256": digest(database),
              "split_disjoint": True, "metrics": scores, "acceptance": {
                  "test_auc_at_least_0_72": test_auc >= 0.72,
                  "test_fpr_below_0_25_at_score_60": test_fpr < 0.25},
              "notes": ["Fixed model specification; training-only preprocessing.",
                        "No test-set tuning or threshold selection; threshold fixed by brief.",
                        "Feature timing is assumed; synthetic data cannot establish real-world generalization."]}
    return report, roc


def load_verified_model(artifact: Path, model_report: Path, database: Path):
    """Load only the trusted Week 4 locally generated artifact after hash checks."""
    report = json.loads(model_report.read_text(encoding="utf-8"))
    if report["database_sha256"] != digest(database):
        raise ValueError("Database differs from Week 4; do not silently reuse metrics")
    if report["model_sha256"] != digest(artifact):
        raise ValueError("Model artifact hash mismatch")
    return joblib.load(artifact), report
