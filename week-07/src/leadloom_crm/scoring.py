"""Validate, score, rank, export and independently reconcile CRM leads."""

import csv
import math
import sqlite3
from collections import Counter
from pathlib import Path

import numpy as np

from leadloom_ml.model import FEATURES, digest, load_verified_model, probabilities

SOURCE_FIELDS = ("lead_id", *FEATURES)
EXPORT_FIELDS = (*SOURCE_FIELDS, "conversion_probability", "lead_score", "priority", "rank")
EXPECTED_COUNT = 5000
PRIORITIES = ("High", "Medium", "Low")


def priority(score: float) -> str:
    if not math.isfinite(score) or not 0 <= score <= 100:
        raise ValueError("Score must be finite and between 0 and 100")
    return "High" if score >= 60 else "Medium" if score >= 40 else "Low"


def read_source(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != SOURCE_FIELDS:
            raise ValueError("Unexpected scoring schema")
        rows = list(reader)
    if len(rows) != EXPECTED_COUNT or len({r["lead_id"] for r in rows}) != EXPECTED_COUNT:
        raise ValueError("Expected 5,000 distinct lead IDs")
    for row in rows:
        if None in row or any(not isinstance(v, str) or not v.strip() for v in row.values()):
            raise ValueError("Blank or malformed scoring input")
        if any(v != v.strip() for v in row.values()):
            raise ValueError("Unexpected whitespace in scoring input")
    return rows


def feature_matrix(rows: list[dict]) -> np.ndarray:
    matrix = []
    for r in rows:
        numeric = (float(r["response_time_hours"]), int(r["rfq_count"]), int(r["website_visits"]))
        if not all(math.isfinite(v) and v >= 0 for v in numeric):
            raise ValueError("Invalid numeric scoring feature")
        matrix.append((r["industry"], r["company_size"], r["enquiry_type"], *numeric))
    return np.array(matrix, dtype=object)


def assert_database_match(database: Path, raw: list[dict], X: np.ndarray) -> None:
    con = sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        actual = con.execute(f"SELECT {', '.join(SOURCE_FIELDS)} FROM new_leads ORDER BY lead_id").fetchall()
    finally:
        con.close()
    expected = sorted([(r["lead_id"], *values) for r, values in zip(raw, X)], key=lambda r: r[0])
    if actual != expected:
        raise ValueError("Scoring records differ from Week 3 database")


def rank_rows(raw: list[dict], p: np.ndarray) -> list[dict]:
    if len(raw) != len(p) or not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError("Invalid scoring probabilities")
    output = []
    for row, prob in zip(raw, p):
        # Export enough precision to preserve the decision at 60.
        score = float(f"{100 * prob:.12f}")
        if (score >= 60) != (prob >= 0.60):
            raise ValueError("Rounded score crosses official threshold")
        output.append({**row, "conversion_probability": f"{prob:.14f}", "lead_score": f"{score:.12f}",
                       "priority": priority(score)})
    output.sort(key=lambda r: (-float(r["lead_score"]), r["lead_id"]))
    return [{**r, "rank": i} for i, r in enumerate(output, start=1)]


def validate_export(path: Path, raw: list[dict], expected: list[dict] | None = None) -> dict:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != EXPORT_FIELDS:
            raise ValueError("CRM header mismatch")
        rows = list(reader)
    if len(rows) != EXPECTED_COUNT or len({r["lead_id"] for r in rows}) != EXPECTED_COUNT:
        raise ValueError("CRM export count or IDs invalid")
    source = {r["lead_id"]: r for r in raw}
    if set(source) != {r["lead_id"] for r in rows}:
        raise ValueError("CRM IDs differ from source")
    scores = []
    for rank, row in enumerate(rows, 1):
        if any(row[key] != source[row["lead_id"]][key] for key in SOURCE_FIELDS):
            raise ValueError("CRM export changed source fields")
        p, score = float(row["conversion_probability"]), float(row["lead_score"])
        if not math.isfinite(p) or not 0 <= p <= 1 or abs(score - 100*p) > 1e-9:
            raise ValueError("Probability/score mismatch")
        if row["priority"] != priority(score) or int(row["rank"]) != rank:
            raise ValueError("Priority or rank mismatch")
        scores.append(score)
    if sorted(rows, key=lambda r: (-float(r["lead_score"]), r["lead_id"])) != rows:
        raise ValueError("CRM ranks not sorted")
    if expected is not None:
        for actual, target in zip(rows, expected):
            if any(str(target[k]) != actual[k] for k in EXPORT_FIELDS):
                raise ValueError("CRM exported value differs from computed result")
    counts = Counter(r["priority"] for r in rows)
    bins = Counter(min(int(score // 10), 9) for score in scores)
    return {
        "records": len(rows), "unique_ids": len(source), "missing_ids": 0,
        "score_min": min(scores), "score_max": max(scores), "score_mean": math.fsum(scores)/len(scores),
        "priority_counts": {key: counts[key] for key in PRIORITIES},
        "score_distribution": [{"label": f"{i*10}–{(i+1)*10}", "count": bins[i]} for i in range(10)],
        "source_fields_preserved": True, "rank_validated": True, "score_probability_reconciled": True,
        "acceptance_5000_scored": True, "export_sha256": digest(path),
    }


def score_batch(database: Path, source: Path, artifact: Path, model_report: Path, output: Path) -> dict:
    model, report = load_verified_model(artifact, model_report, database)
    if list(FEATURES) != report["features"]:
        raise ValueError("Model feature contract mismatch")
    if digest(source) != report["source_hashes"][source.name]:
        raise ValueError("Source changed since Week 4")
    raw = read_source(source)
    X = feature_matrix(raw)
    assert_database_match(database, raw, X)
    encoder = model.named_steps["preprocessing"].named_transformers_["category"]
    for i, categories in enumerate(encoder.categories_):
        if set(X[:, i]) - set(categories):
            raise ValueError(f"Unseen categorical level in {FEATURES[i]}")
    ranked = rank_rows(raw, probabilities(model, X))
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=EXPORT_FIELDS)
            writer.writeheader()
            writer.writerows(ranked)
        evidence = validate_export(temporary, raw, ranked)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return {
        **evidence, "model_sha256": report["model_sha256"], "database_sha256": report["database_sha256"],
        "source_sha256": digest(source), "source_unchanged": True,
        "priority_policy": {"High": "score >= 60", "Medium": "40 <= score < 60", "Low": "score < 40"},
        "score_definition": "100 × logistic regression estimate of conversion probability",
        "notes": ["New leads have no outcomes; scores are predictions, not actual conversions.",
                  "40 is a proposed operational boundary, not an official client requirement.",
                  "Prediction-time feature availability has not been confirmed for live deployment.",
                  "No model retraining; existing Week 4 artifact and database verified."],
    }
