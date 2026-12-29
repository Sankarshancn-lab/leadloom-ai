"""Integrate frozen-model, feature, narrative, notebook and dashboard evidence."""

import hashlib
import html
import json
import tempfile
import zipfile
from pathlib import Path

from leadloom_fpr.audit import run_validation
from leadloom_fpr.reporting import validate_evidence
from leadloom_fpr.submission import MANIFEST, PACKAGE_FILES, SIZE_LIMIT
from leadloom_importance.importance import analyze
from leadloom_ml.model import FEATURES, load_verified_model
from leadloom_dashboard.dashboard import render

from .aggregates import calculate_narrative, compare, read_csv, validate_csv_table


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_frozen_model(root: Path) -> dict:
    fresh = run_validation(root)
    validate_evidence(fresh)
    saved = read_json(root / "week-10/reports/frozen_model_validation.json")
    compare(fresh, saved, "fresh Week 10 verification")
    return fresh


def verify_importance(root: Path, frozen: dict) -> dict:
    stored = read_json(root / "week-05/reports/feature_importance.json")
    model, model_report = load_verified_model(
        root / "artifacts/leadloom_logistic.joblib",
        root / "week-04/reports/model_metrics.json",
        root / "data/processed/leadloom.sqlite",
    )
    if stored["model_sha256"] != model_report["model_sha256"]:
        raise ValueError("Feature importance references a different artifact")
    fresh = analyze(model, root / "data/processed/leadloom.sqlite",
                    root / "data/raw/p207_new_leads_to_score.csv")
    expected = {key: value for key, value in stored.items() if key != "model_sha256"}
    compare(fresh, expected, "Week 5 feature importance")
    compare(fresh["validation_auc"], frozen["historical_validation"]["roc_auc"], "validation AUC")
    if set(row["feature"] for row in fresh["permutation_importance"]) != set(FEATURES):
        raise ValueError("Permutation importance does not cover all original features")
    validate_csv_table(root / "week-05/reports/coefficients.csv", fresh["coefficients"])
    validate_csv_table(root / "week-05/reports/permutation_importance.csv", fresh["permutation_importance"])
    return {**fresh, "model_sha256": stored["model_sha256"],
            "coefficient_count": len(fresh["coefficients"]),
            "permutation_features": len(fresh["permutation_importance"]),
            "validation_only": True, "csv_tables_reconciled": True}


def verify_narrative(root: Path, frozen: dict, importance: dict) -> tuple[dict, set[str]]:
    history = read_csv(root / "data/raw/p207_leads.csv")
    crm = read_csv(root / "artifacts/crm_lead_scores.csv")
    fresh = calculate_narrative(history, crm)
    stored = read_json(root / "week-08/reports/narrative_metrics.json")
    for key, value in fresh.items():
        compare(value, stored[key], f"Week 8 {key}")
    week4 = read_json(root / "week-04/reports/model_metrics.json")
    compare(stored["test_metrics"], week4["metrics"]["test"], "Week 8 historical model metrics")
    compare(stored["feature_importance"], importance["permutation_importance"], "Week 8 feature importance")
    compare(stored["data_quality"], importance["new_lead_quality"], "Week 8 data quality")
    new = frozen["new_leads_predicted_only"]
    compare(stored["scoring_predicted"]["priority_counts"], new["priority_counts"], "Week 10/8 priority counts")
    compare(stored["scoring_predicted"]["leads"], new["records"], "Week 10/8 new lead count")
    if not stored["source_reconciliation_passed"]:
        raise ValueError("Week 8 source reconciliation not recorded as passed")
    if stored["export_sha256"] != new["export_sha256"]:
        raise ValueError("Week 8 CRM export hash differs")
    if stored["model_sha256"] != importance["model_sha256"]:
        raise ValueError("Week 8 model hash differs")
    return stored, {r["lead_id"] for r in history} | {r["lead_id"] for r in crm}


def verify_dashboard(root: Path, narrative: dict, identifiers: set[str]) -> dict:
    existing = root / "week-09/reports/dashboard_v1.html"
    page = existing.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="leadloom-dashboard-") as temp:
        regenerated = Path(temp) / "dashboard.html"
        render(narrative, regenerated)
        if regenerated.read_text(encoding="utf-8") != page:
            raise ValueError("Week 9 dashboard differs from independently reconciled evidence")
    if "{{" in page or any(identifier and identifier in page for identifier in identifiers):
        raise ValueError("Dashboard has unresolved tokens or exposes lead identifiers")
    for cohort in narrative["industry_cohorts"]:
        if f'<option>{html.escape(cohort["name"])}</option>' not in page:
            raise ValueError("Dashboard industry filter option missing")
    return {"path": existing.relative_to(root).as_posix(), "sha256": digest(existing),
            "regenerated_match": True, "industry_filter_options": len(narrative["industry_cohorts"]),
            "aggregate_only": True, "browser_interaction": "Pending manual verification"}


def inspect_notebooks(root: Path) -> dict:
    import nbformat

    result = {}
    m2 = read_json(root / "week-10/reports/week10_m2_status.json")
    if m2["status"] != "PASS" or m2["notebook"]["executed"] is not True:
        raise ValueError("Week 10 real kernel execution is not verified")
    for week in (8, 9, 10):
        relative = f"week-{week:02d}/notebooks/week_{week:02d}_analysis.ipynb"
        path = root / relative
        nb = nbformat.read(path, as_version=4)
        nbformat.validate(nb)
        code = [c for c in nb.cells if c.cell_type == "code"]
        markdown = [c for c in nb.cells if c.cell_type == "markdown" and c.source.strip()]
        errors = sum(out.get("output_type") == "error" for c in code for out in c.outputs)
        if not code or not markdown or errors:
            raise ValueError(f"Notebook lacks analysis/narrative or contains errors: {relative}")
        nonempty = all(bool(c.source.strip()) for c in code)
        if not nonempty:
            raise ValueError(f"Empty analysis code cell: {relative}")
        kernel_verified = week == 10
        if kernel_verified and (
            len(code) != m2["notebook"]["code_cells"] or
            any(not isinstance(c.execution_count, int) or c.execution_count < 1 for c in code)
        ):
            raise ValueError("Week 10 notebook execution metadata differs from M2 evidence")
        result[f"week_{week:02d}"] = {
            "path": relative, "sha256": digest(path), "code_cells": len(code),
            "markdown_cells": len(markdown), "error_outputs": errors,
            "valid_notebook": True, "real_kernel_execution_verified": kernel_verified,
            "execution_note": "Actual M2 kernel execution recorded" if kernel_verified else
                "Valid notebook structure; prior stored outputs are not proof of real kernel execution",
        }
    return result


def verify_week10_archive(root: Path) -> dict:
    m2 = read_json(root / "week-10/reports/week10_m2_status.json")
    expected = m2["submission"]
    if m2["status"] != "PASS" or not expected["verified"]:
        raise ValueError("Week 10 submission was not verified")
    path = root / "submissions/LeadLoom_AI_Week_10.zip"
    size = path.stat().st_size
    if size != expected["bytes"] or size >= SIZE_LIMIT or digest(path) != expected["zip_sha256"]:
        raise ValueError("Week 10 archive hash or size changed")
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != {*PACKAGE_FILES, MANIFEST}:
            raise ValueError("Week 10 archive content validation failed")
        if len(archive.namelist()) != expected["entries"]:
            raise ValueError("Week 10 archive file count changed")
        manifest = json.loads(archive.read(MANIFEST))
        entries = manifest["files"]
        if {item["path"] for item in entries} != set(PACKAGE_FILES):
            raise ValueError("Week 10 submission manifest incomplete")
        for item in entries:
            data = archive.read(item["path"])
            if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError("Week 10 submission manifest mismatch")
            if data != (root / item["path"]).read_bytes():
                raise ValueError(f"Current file differs from Week 10 archive: {item['path']}")
        if archive.read(MANIFEST) != (root / MANIFEST).read_bytes():
            raise ValueError("Current Week 10 manifest differs from archive")
    return expected
