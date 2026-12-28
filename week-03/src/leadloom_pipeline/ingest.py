"""Fail-fast source validation and atomic SQLite database creation."""

import csv
import hashlib
import math
import sqlite3
import tempfile
from datetime import date
from pathlib import Path

FEATURE_FIELDS = ("industry", "company_size", "enquiry_type",
                  "response_time_hours", "rfq_count", "website_visits")
HISTORY_FIELDS = ("lead_id", "created_date", *FEATURE_FIELDS, "converted")
NEW_FIELDS = ("lead_id", *FEATURE_FIELDS)
TRAIN_END = date(2026, 8, 1)
VALIDATION_END = date(2026, 10, 1)
HISTORY_START = date(2025, 12, 1)
HISTORY_END = date(2026, 11, 30)
SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_record(raw: dict, historical: bool) -> tuple:
    fields = HISTORY_FIELDS if historical else NEW_FIELDS
    if any(not isinstance(raw.get(f), str) or not raw[f].strip() for f in fields):
        raise ValueError("Blank or malformed required value")
    if any(raw[f] != raw[f].strip() for f in fields):
        raise ValueError("Unexpected leading/trailing whitespace; review raw input")
    numeric = float(raw["response_time_hours"])
    rfqs, visits = int(raw["rfq_count"]), int(raw["website_visits"])
    if not math.isfinite(numeric) or min(numeric, rfqs, visits) < 0:
        raise ValueError("Numeric features must be finite and nonnegative")
    feature_values = (*[raw[f] for f in FEATURE_FIELDS[:3]], numeric, rfqs, visits)
    if historical:
        created = date.fromisoformat(raw["created_date"])
        if not HISTORY_START <= created <= HISTORY_END:
            raise ValueError("Date outside documented historical period")
        label = int(raw["converted"])
        if label not in (0, 1):
            raise ValueError("Target must be binary")
        return (raw["lead_id"], created.isoformat(), *feature_values, label)
    return (raw["lead_id"], *feature_values)


def read_records(path: Path, historical: bool) -> list[tuple]:
    expected = HISTORY_FIELDS if historical else NEW_FIELDS
    records, seen = [], set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or set(fields) != set(expected):
            raise ValueError(f"Unexpected header: {path.name}")
        for line, raw in enumerate(reader, start=2):
            try:
                if None in raw:
                    raise ValueError("Unexpected extra field")
                record = parse_record(raw, historical)
                if record[0] in seen:
                    raise ValueError("Duplicate lead ID")
                seen.add(record[0])
                records.append(record)
            except (ValueError, TypeError, OverflowError) as error:
                raise ValueError(f"{path.name}, line {line}: {error}") from error
    if not records:
        raise ValueError(f"No records: {path.name}")
    return records


def build_database(data_dir: Path, destination: Path) -> dict:
    """Validate both inputs, write a temporary database, then replace on success."""
    history_path = data_dir / "p207_leads.csv"
    new_path = data_dir / "p207_new_leads_to_score.csv"
    inputs = [history_path, new_path]
    before = {p.name: sha256(p) for p in inputs}
    history = read_records(history_path, True)
    new = read_records(new_path, False)
    if {r[0] for r in history} & {r[0] for r in new}:
        raise ValueError("Historical and scoring IDs overlap")
    if before != {p.name: sha256(p) for p in inputs}:
        raise ValueError("Input files changed during ingestion")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        candidate = Path(temp) / "pipeline.sqlite"
        connection = sqlite3.connect(candidate)
        try:
            connection.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
            with connection:
                connection.executemany(
                    "INSERT INTO historical_leads VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", history)
                connection.executemany(
                    "INSERT INTO new_leads VALUES (?, ?, ?, ?, ?, ?, ?)", new)
                sizes = {view: connection.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0]
                         for view in ("historical_leads", "new_leads", "training_leads",
                                      "validation_leads", "test_leads")}
                if sum(sizes[v] for v in ("training_leads", "validation_leads", "test_leads")) != len(history):
                    raise ValueError("Split sizes do not reconcile")
                if not all(sizes[v] for v in ("training_leads", "validation_leads", "test_leads")):
                    raise ValueError("Empty chronological split")
                if sizes["historical_leads"] != len(history) or sizes["new_leads"] != len(new):
                    raise ValueError("Row counts do not reconcile")
                if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("Database integrity check failed")
        finally:
            connection.close()
        candidate.replace(destination)
    return {"input_sha256": before, "row_counts": sizes, "sqlite_version": sqlite3.sqlite_version,
            "split_policy": {"training_before": str(TRAIN_END),
                             "validation_before": str(VALIDATION_END)},
            "raw_modified": False, "integrity_check": "ok"}
