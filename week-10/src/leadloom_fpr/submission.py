"""Explicit aggregate-only Week 10 submission manifest and ZIP validation."""

import hashlib
import json
import zipfile
from pathlib import Path

SIZE_LIMIT = 10_000_000  # below 10 decimal MB even if the portal uses MiB
MANIFEST = "week-10/reports/submission_manifest.json"
PACKAGE_FILES = (
    "week-10/README.md",
    "week-10/docs/m2_reproduction.md",
    "week-10/docs/insights_note.md",
    "week-10/notebooks/week_10_analysis.ipynb",
    "week-10/reports/frozen_model_validation.json",
    "week-10/reports/week_10_evidence.html",
    "week-10/reports/acceptance_checklist.csv",
    "week-10/reports/test_results.txt",
    "week-10/scripts/run_week10_m1.py",
    "week-10/scripts/run_week10_m2.py",
    "week-10/src/leadloom_fpr/__init__.py",
    "week-10/src/leadloom_fpr/audit.py",
    "week-10/src/leadloom_fpr/metrics.py",
    "week-10/src/leadloom_fpr/reporting.py",
    "week-10/src/leadloom_fpr/notebook.py",
    "week-10/src/leadloom_fpr/submission.py",
    "week-10/tests/test_fpr_metrics.py",
    "week-10/tests/test_week10_reporting.py",
)


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(value, encoding="utf-8")
    temp.replace(path)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def create_submission(root: Path) -> dict:
    """Create and verify a ZIP from a strict file allowlist."""
    if len(PACKAGE_FILES) != len(set(PACKAGE_FILES)):
        raise ValueError("Duplicate submission file names")
    manifest = []
    stored = {}
    for name in PACKAGE_FILES:
        source = root / name
        if not source.is_file():
            raise ValueError(f"Submission file missing: {name}")
        data = source.read_bytes()
        stored[name] = data
        manifest.append({"path": name, "bytes": len(data), "sha256": sha256(data)})
    write_text(root / MANIFEST, json.dumps({"aggregate_only": True, "files": manifest}, indent=2) + "\n")
    stored[MANIFEST] = (root / MANIFEST).read_bytes()

    destination = root / "submissions" / "LeadLoom_AI_Week_10.zip"
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in stored.items():
                # Fixed timestamps make unchanged input packages reproducible.
                info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, data)
        size = temp.stat().st_size
        if size >= SIZE_LIMIT:
            raise ValueError(f"ZIP exceeds strict size limit: {size} bytes")
        with zipfile.ZipFile(temp) as archive:
            if archive.testzip() is not None or set(archive.namelist()) != set(stored):
                raise ValueError("ZIP content or CRC check failed")
            if any(archive.read(name) != data for name, data in stored.items()):
                raise ValueError("ZIP content does not match the verified submission files")
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)
    return {"path": destination.relative_to(root).as_posix(), "bytes": size,
            "strict_limit_bytes": SIZE_LIMIT, "entries": len(stored),
            "zip_sha256": sha256(destination.read_bytes()), "verified": True}
