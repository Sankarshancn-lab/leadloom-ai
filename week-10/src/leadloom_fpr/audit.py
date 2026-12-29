"""Read-only source, cohort, model and CRM reconciliation."""

import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np

from leadloom_crm.scoring import (
    assert_database_match,
    feature_matrix,
    rank_rows,
    read_source,
    validate_export,
)
from leadloom_ml.model import FEATURES, VIEWS, digest, load_verified_model, probabilities

from .metrics import THRESHOLD, classify, evaluate_fixed_threshold, reconcile_reference

HISTORICAL_FIELDS = ("lead_id", "created_date", *FEATURES, "converted")
EXPECTED_COUNTS = {"training": 7960, "validation": 2022, "test": 2018}


def historical_records(path: Path) -> list[tuple]:
    """Construct typed records using the existing numeric feature contract."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not set(HISTORICAL_FIELDS).issubset(reader.fieldnames or ()):
            raise ValueError("Historical source lacks required columns")
        raw = list(reader)
    if len(raw) != 12000 or len({r["lead_id"] for r in raw}) != len(raw):
        raise ValueError("Expected 12,000 distinct historical lead IDs")
    for row in raw:
        if None in row or any(not isinstance(row[key], str) or not row[key].strip()
                              for key in HISTORICAL_FIELDS):
            raise ValueError("Blank or malformed historical data")
        if row["converted"] not in {"0", "1"}:
            raise ValueError("Historical conversion labels must be 0 or 1")
    features = feature_matrix(raw)
    return sorted(
        [(row["lead_id"], row["created_date"], *values, int(row["converted"]))
         for row, values in zip(raw, features)],
        key=lambda row: row[0],
    )


def read_verified_cohorts(database: Path, raw_path: Path) -> dict:
    """Match SQL history and each split to raw records; never modify SQLite."""
    expected = historical_records(raw_path)
    by_id = {row[0]: row for row in expected}
    fields = ", ".join(HISTORICAL_FIELDS)
    connection = sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        connection.execute("PRAGMA query_only = ON")
        if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity check failed")
        historical = connection.execute(
            f"SELECT {fields} FROM historical_leads ORDER BY lead_id"
        ).fetchall()
        if historical != expected:
            raise ValueError("Historical SQL rows do not match the original CSV")
        cohorts = {
            split: connection.execute(f"SELECT {fields} FROM {view} ORDER BY lead_id").fetchall()
            for split, view in VIEWS.items()
        }
    finally:
        connection.close()

    observed_ids = set()
    previous_max_date = None
    for split in ("training", "validation", "test"):
        rows = cohorts[split]
        ids = {row[0] for row in rows}
        if len(rows) != EXPECTED_COUNTS[split] or len(ids) != len(rows):
            raise ValueError(f"{split} cohort count or identifiers changed")
        if ids & observed_ids:
            raise ValueError(f"{split} cohort overlaps an earlier cohort")
        if any(by_id.get(row[0]) != row for row in rows):
            raise ValueError(f"{split} cohort differs from historical source")
        dates = [datetime.fromisoformat(str(row[1])).date() for row in rows]
        if previous_max_date is not None and min(dates) < previous_max_date:
            raise ValueError("Historical cohort date ranges are not chronological")
        previous_max_date = max(dates)
        observed_ids.update(ids)
    if observed_ids != set(by_id):
        raise ValueError("Historical cohorts do not fully partition the raw source")
    return cohorts


def inspect_model_contract(model, report: dict) -> None:
    """Verify the fitted model is using the recorded specification and features."""
    if list(FEATURES) != report["features"]:
        raise ValueError("Week 4 feature contract changed")
    if report["metrics"]["test"]["threshold"] != THRESHOLD:
        raise ValueError("Week 4 test threshold is not the official cutoff")
    if set(model.classes_) != {0, 1} or model.n_features_in_ != len(FEATURES):
        raise ValueError("Frozen pipeline classes or feature count are invalid")
    classifier = model.named_steps["classifier"]
    if type(classifier).__name__ != "LogisticRegression":
        raise ValueError("Unexpected classifier")
    params = classifier.get_params()
    for key in ("C", "solver", "max_iter"):
        if params[key] != report["parameters"][key]:
            raise ValueError(f"Model parameter differs from Week 4: {key}")
    if params["random_state"] != report["parameters"]["seed"]:
        raise ValueError("Model random seed differs from Week 4")


def cohort_metrics(model, rows: list[tuple]) -> dict:
    """Infer only from the persisted model, not a newly fitted model."""
    matrix = np.asarray([row[2:-1] for row in rows], dtype=object)
    labels = np.asarray([row[-1] for row in rows], dtype=int)
    return evaluate_fixed_threshold(labels, probabilities(model, matrix))


def run_validation(root: Path) -> dict:
    """Recompute official evidence and check protected inputs are unchanged."""
    raw_dir = root / "data" / "raw"
    historical = raw_dir / "p207_leads.csv"
    new_source = raw_dir / "p207_new_leads_to_score.csv"
    dictionary = raw_dir / "p207_data_dictionary.md"
    database = root / "data" / "processed" / "leadloom.sqlite"
    artifact = root / "artifacts" / "leadloom_logistic.joblib"
    crm_export = root / "artifacts" / "crm_lead_scores.csv"
    reference_path = root / "week-04" / "reports" / "model_metrics.json"
    protected = (historical, new_source, dictionary, database, artifact, crm_export, reference_path)
    before = {path.relative_to(root).as_posix(): digest(path) for path in protected}
    report = json.loads(reference_path.read_text(encoding="utf-8"))

    for path in (historical, new_source):
        if digest(path) != report["source_hashes"][path.name]:
            raise ValueError(f"Raw data hash does not match Week 4: {path.name}")
    if digest(database) != report["database_sha256"]:
        raise ValueError("Database hash differs from Week 4")
    if digest(artifact) != report["model_sha256"]:
        raise ValueError("Model hash differs from Week 4")
    model, _ = load_verified_model(artifact, reference_path, database)
    inspect_model_contract(model, report)
    cohorts = read_verified_cohorts(database, historical)

    test = cohort_metrics(model, cohorts["test"])
    validation = cohort_metrics(model, cohorts["validation"])
    reconcile_reference(test, report["metrics"]["test"])
    reconcile_reference(validation, report["metrics"]["validation"])

    # Unlabelled leads: validate scores and rankings, not classification quality.
    raw = read_source(new_source)
    matrix = feature_matrix(raw)
    assert_database_match(database, raw, matrix)
    p = probabilities(model, matrix)
    high = int(np.count_nonzero(classify(p)))
    expected_export = rank_rows(raw, p)
    crm = validate_export(crm_export, raw, expected_export)
    if crm["priority_counts"]["High"] != high:
        raise ValueError("New-lead high priority count does not match unrounded probabilities")

    after = {path.relative_to(root).as_posix(): digest(path) for path in protected}
    if before != after:
        raise ValueError("Protected input changed during validation")

    return {
        "status": "PASS" if test["fpr_acceptance"] and test["roc_auc"] >= 0.72 else "FAIL",
        "methodology": {
            "dataset": "synthetic historical leads, held-out test cohort",
            "score_definition": "100 times probability of conversion",
            "threshold_rule": "probability >= 0.60 (score >= 60)",
            "fpr_formula": "FP / (FP + TN)",
            "no_retraining": True,
            "no_test_threshold_tuning": True,
            "protected_inputs_unchanged": True,
            "historical_raw_sql_reconciled": True,
            "cohort_ids_disjoint": True,
            "cohort_dates_chronological": True,
            "model_parameters_verified": True,
            "week04_test_and_validation_metrics_reconciled": True,
            "data_dictionary_path": dictionary.relative_to(root).as_posix(),
        },
        "source_sha256": before,
        "cohort_counts": {split: len(rows) for split, rows in cohorts.items()},
        "historical_test": test,
        "historical_validation": validation,
        "new_leads_predicted_only": {
            "records": crm["records"],
            "unique_ids": crm["unique_ids"],
            "priority_counts": crm["priority_counts"],
            "score_min": crm["score_min"],
            "score_max": crm["score_max"],
            "score_mean": crm["score_mean"],
            "score_distribution": crm["score_distribution"],
            "export_sha256": crm["export_sha256"],
            "export_reconciled_to_frozen_model": True,
            "classification_metrics_applicable": False,
        },
        "acceptance": {"test_auc_at_least_0_72": test["roc_auc"] >= 0.72,
                       "test_fpr_below_0_25_at_score_60": test["fpr_acceptance"]},
        "limitations": [
            "Data are synthetic; no real IndiaMART operational outcomes are established.",
            "New leads have no known conversion outcomes; classification quality is not measurable.",
            "Engagement feature timing must be verified before operational use.",
        ],
    }
