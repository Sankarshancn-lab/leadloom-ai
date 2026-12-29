"""Build SQL narrative metrics from verified historical and CRM inputs."""

import csv
import json
import sqlite3
from pathlib import Path

from leadloom_ml.model import digest
from leadloom_crm.scoring import read_source, validate_export

SQL = Path(__file__).resolve().parents[2] / "sql"


def query(con, statement, parameters=()):
    con.row_factory = sqlite3.Row
    return [dict(row) for row in con.execute(statement, parameters)]


def load_scored(connection, path: Path):
    """Materialize only aggregate-analysis columns in ephemeral SQLite."""
    connection.execute(
        "CREATE TABLE scored_leads (lead_id TEXT PRIMARY KEY, industry TEXT NOT NULL, "
        "company_size TEXT NOT NULL, enquiry_type TEXT NOT NULL, "
        "lead_score REAL NOT NULL CHECK(lead_score BETWEEN 0 AND 100), "
        "priority TEXT NOT NULL CHECK(priority IN ('High','Medium','Low')))"
    )
    with path.open(encoding="utf-8", newline="") as handle:
        records = [(r["lead_id"], r["industry"], r["company_size"], r["enquiry_type"],
                    float(r["lead_score"]), r["priority"]) for r in csv.DictReader(handle)]
    connection.executemany("INSERT INTO scored_leads VALUES (?, ?, ?, ?, ?, ?)", records)


def cohort_aggregates(con, industry=None):
    where, args = (" WHERE industry = ?", (industry,)) if industry else ("", ())
    result = query(con, "SELECT COUNT(*) AS leads, AVG(lead_score) AS mean_score, "
                   "MIN(lead_score) AS min_score, MAX(lead_score) AS max_score FROM scored_leads" + where, args)[0]
    counts = query(con, "SELECT priority, COUNT(*) AS count FROM scored_leads" + where + " GROUP BY priority", args)
    result["priority_counts"] = {p: 0 for p in ("High", "Medium", "Low")}
    result["priority_counts"].update({r["priority"]: r["count"] for r in counts})
    hist = query(con, "SELECT MIN(CAST(lead_score / 10 AS INTEGER), 9) AS bin, COUNT(*) AS count "
                 "FROM scored_leads" + where + " GROUP BY bin ORDER BY bin", args)
    bins = {r["bin"]: r["count"] for r in hist}
    result["score_bins"] = [{"label": f"{i*10}–{(i+1)*10}", "count": bins.get(i, 0)} for i in range(10)]
    return result


def raw_historical(path):
    count = positive = 0
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            count += 1
            positive += int(row["converted"])
    return {"leads": count, "converted": positive, "conversion_rate": positive / count}


def build_analytics(root: Path):
    database = root / "data/processed/leadloom.sqlite"
    crm = root / "artifacts/crm_lead_scores.csv"
    source = root / "data/raw/p207_new_leads_to_score.csv"
    historical = root / "data/raw/p207_leads.csv"
    model = json.loads((root / "week-04/reports/model_metrics.json").read_text(encoding="utf-8"))
    quality = json.loads((root / "week-05/reports/feature_importance.json").read_text(encoding="utf-8"))
    export = json.loads((root / "week-07/reports/crm_export_evidence.json").read_text(encoding="utf-8"))
    if digest(database) != model["database_sha256"] or digest(crm) != export["export_sha256"]:
        raise ValueError("Database or CRM export hash mismatch")
    if export["model_sha256"] != model["model_sha256"] or quality["model_sha256"] != model["model_sha256"]:
        raise ValueError("Reports refer to different models")
    for path in (source, historical):
        if digest(path) != model["source_hashes"][path.name]:
            raise ValueError("Raw source hash mismatch")
    verified = validate_export(crm, read_source(source))
    con = sqlite3.connect(":memory:")
    db = sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        load_scored(con, crm)
        actual = query(db, (SQL / "historical_summary.sql").read_text(encoding="utf-8"))[0]
        priority = query(con, (SQL / "priority_summary.sql").read_text(encoding="utf-8"))
        industry = query(con, (SQL / "industry_summary.sql").read_text(encoding="utf-8"))
        cohorts = [{"name": "All industries", **cohort_aggregates(con)}]
        cohorts += [{"name": r["industry"], **cohort_aggregates(con, r["industry"])} for r in industry]
        segment = query(con, "SELECT company_size, COUNT(*) AS leads, AVG(lead_score) AS mean_score, "
                        "SUM(priority='High') AS high_priority FROM scored_leads GROUP BY company_size ORDER BY company_size")
        enquiries = query(con, "SELECT enquiry_type, COUNT(*) AS leads, AVG(lead_score) AS mean_score, "
                          "SUM(priority='High') AS high_priority FROM scored_leads GROUP BY enquiry_type ORDER BY enquiry_type")
    finally:
        con.close()
        db.close()
    raw = raw_historical(historical)
    if actual != raw:
        raise ValueError("Two historical headline counts differ from raw source")
    if cohorts[0]["leads"] != verified["records"] or cohorts[0]["priority_counts"] != verified["priority_counts"]:
        raise ValueError("CRM aggregation does not reconcile")
    if abs(cohorts[0]["mean_score"] - export["score_mean"]) > 1e-9:
        raise ValueError("CRM mean differs from scoring evidence")
    if any(sum(c["priority_counts"].values()) != c["leads"] or
           sum(b["count"] for b in c["score_bins"]) != c["leads"] for c in cohorts):
        raise ValueError("Cohort totals do not reconcile")
    return {
        "historical_observed": actual, "raw_reconciliation": raw,
        "scoring_predicted": cohorts[0], "priority_summary": priority, "industry_summary": industry,
        "company_size_summary": segment, "enquiry_type_summary": enquiries, "industry_cohorts": cohorts,
        "test_metrics": model["metrics"]["test"], "feature_importance": quality["permutation_importance"],
        "data_quality": quality["new_lead_quality"], "model_sha256": model["model_sha256"],
        "export_sha256": export["export_sha256"], "source_reconciliation_passed": True,
        "definitions": {"conversion_rate": "Historical conversions / historical leads",
                        "lead_score": "100 × estimated probability; not actual conversion",
                        "high_priority": "score >= 60", "FPR": "FP / (FP + TN) on labeled test set",
                        "AUC": "Ranking discrimination on labeled test set"},
        "limitations": ["Synthetic data; external validity not established.",
                        "New lead outcomes unavailable; no actual conversion rate for the scored batch.",
                        "Engagement features must be available before scoring; threshold 40 is proposed only."],
    }
