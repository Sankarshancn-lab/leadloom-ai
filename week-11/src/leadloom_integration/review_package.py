"""Create a verified, aggregate-only Week 11 client review archive."""

import json
import re
import zipfile
from pathlib import Path

from leadloom_fpr.submission import SIZE_LIMIT, sha256, write_text

MANIFEST = "week-11/reports/review_submission_manifest.json"
FILES = (
    "week-04/reports/model_metrics.json",
    "week-05/reports/feature_importance.json",
    "week-05/reports/coefficients.csv",
    "week-05/reports/permutation_importance.csv",
    "week-08/reports/narrative_metrics.json",
    "week-09/reports/dashboard_v1.html",
    "week-10/reports/frozen_model_validation.json",
    "week-10/reports/week_10_evidence.html",
    "week-11/README.md",
    "week-11/docs/m4_reproduction.md",
    "week-11/docs/business_narrative.md",
    "week-11/docs/mentor_review_request.md",
    "week-11/docs/mentor_review_form.md",
    "week-11/docs/browser_filter_checks.md",
    "week-11/docs/operational_readiness.md",
    "week-11/notebooks/week_11_consolidated.ipynb",
    "week-11/reports/week11_m3_status.json",
    "week-11/reports/integration_evidence.json",
    "week-11/reports/artifact_manifest.json",
    "week-11/reports/regression_results.json",
    "week-11/reports/regression_test_results.txt",
    "week-11/reports/m4_test_results.txt",
    "week-11/reports/final_criteria_to_evidence.csv",
    "week-11/reports/final_criteria_to_evidence.json",
    "week-11/reports/gap_register.csv",
    "week-11/reports/gap_register.json",
    "week-11/reports/client_review.html",
    "week-11/scripts/run_week11_m3.py",
    "week-11/scripts/run_week11_m4.py",
    "week-11/src/leadloom_integration/__init__.py",
    "week-11/src/leadloom_integration/aggregates.py",
    "week-11/src/leadloom_integration/criteria.py",
    "week-11/src/leadloom_integration/regression.py",
    "week-11/src/leadloom_integration/verification.py",
    "week-11/src/leadloom_integration/review.py",
    "week-11/src/leadloom_integration/client_notebook.py",
    "week-11/src/leadloom_integration/review_package.py",
    "week-11/tests/test_integration.py",
    "week-11/tests/test_review.py",
)


def validate_private_boundary(name: str, data: bytes, identifiers: set[bytes]) -> None:
    """Block lead identifiers in review content; private inputs are never allowed."""
    if name.startswith(("data/", "artifacts/")) or name.endswith((".joblib", ".sqlite", ".db")):
        raise ValueError("Private source or model cannot be included in review archive")
    if name.endswith(".py"):
        return  # Source code contains no data rows; test examples may use fixture identifiers.
    # Exact identifier token check, plus escaped HTML/JSON are covered by the token boundaries.
    tokens = set(re.findall(rb"[A-Za-z0-9_-]+", data))
    if tokens & identifiers:
        raise ValueError(f"Potential row-level lead identifier in {name}")


def create_review_zip(root: Path, identifiers: set[bytes]) -> dict:
    stored, records = {}, []
    for name in FILES:
        source = root / name
        if not source.is_file():
            raise ValueError(f"Missing review artifact: {name}")
        data = source.read_bytes()
        validate_private_boundary(name, data, identifiers)
        stored[name] = data
        records.append({"path": name, "bytes": len(data), "sha256": sha256(data)})
    write_text(root / MANIFEST, json.dumps({"aggregate_only": True, "files": records}, indent=2) + "\n")
    stored[MANIFEST] = (root / MANIFEST).read_bytes()
    destination = root / "submissions/LeadLoom_AI_Week_11.zip"
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(pending, "w") as archive:
            for name, content in stored.items():
                item = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(item, content)
        size = pending.stat().st_size
        if size >= SIZE_LIMIT:
            raise ValueError(f"Week 11 submission exceeds 10 MB: {size} bytes")
        with zipfile.ZipFile(pending) as archive:
            if archive.testzip() is not None or set(archive.namelist()) != set(stored):
                raise ValueError("Week 11 submission CRC or member check failed")
            if any(archive.read(name) != data for name, data in stored.items()):
                raise ValueError("Week 11 submission differs from verified evidence")
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)
    return {"path": destination.relative_to(root).as_posix(), "verified": True, "bytes": size,
            "entries": len(stored), "zip_sha256": sha256(destination.read_bytes()),
            "row_level_data_excluded": True, "strict_limit_bytes": SIZE_LIMIT}
