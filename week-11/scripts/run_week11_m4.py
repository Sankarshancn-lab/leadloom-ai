"""Close technical handoff gaps and prepare a verified Week 11 review package."""

import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for week in (4, 5, 7, 8, 9, 10, 11):
    sys.path.insert(0, str(ROOT / f"week-{week:02d}" / "src"))

from leadloom_fpr.submission import sha256, write_text
from leadloom_integration.aggregates import read_csv
from leadloom_integration.client_notebook import execute_consolidated
from leadloom_integration.review import (
    CONSOLIDATED, browser_checklist, build_gaps, final_criteria, narrative_markdown,
    require_m3, review_html, to_csv,
)
from leadloom_integration.review_package import FILES, create_review_zip


def save_json(path: Path, value) -> None:
    write_text(path, json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + "\n")


def main() -> int:
    reports = ROOT / "week-11/reports"
    docs = ROOT / "week-11/docs"
    status_path = reports / "week11_m4_status.json"
    stage = "M3 preflight"
    try:
        evidence, criteria, m3 = require_m3(ROOT)
        protected_paths = (
            reports / "week11_m3_status.json", reports / "integration_evidence.json",
            reports / "criteria_to_evidence.json", reports / "artifact_manifest.json",
            reports / "regression_results.json", reports / "regression_test_results.txt",
        )
        before = {path: sha256(path.read_bytes()) for path in protected_paths}
        print("M3 and prior evidence rechecked: PASS", flush=True)

        stage = "Week 11 combined unit tests"
        completed = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "week-11/tests", "-v"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace", check=False,
        )
        print(completed.stdout, flush=True)
        write_text(reports / "m4_test_results.txt", completed.stdout)
        passed = re.search(r"Ran (\d+) tests?", completed.stdout)
        if completed.returncode or not passed or int(passed.group(1)) == 0:
            raise ValueError("Week 11 combined tests failed")
        unit_count = int(passed.group(1))

        stage = "Consolidated real-kernel notebook"
        print("Executing consolidated notebook using current Python...", flush=True)
        notebook = execute_consolidated(ROOT, ROOT / CONSOLIDATED)
        print(f"Notebook: PASS | {notebook['code_cells']} executed code cells", flush=True)

        stage = "Evidence table, review material and gap register"
        rows = final_criteria(criteria, notebook)
        gaps = build_gaps(evidence, notebook)
        save_json(reports / "final_criteria_to_evidence.json", rows)
        write_text(reports / "final_criteria_to_evidence.csv",
                   to_csv(rows, ("id", "criterion", "result", "status", "evidence")))
        save_json(reports / "gap_register.json", gaps)
        write_text(reports / "gap_register.csv", to_csv(gaps))
        write_text(docs / "business_narrative.md", narrative_markdown(evidence))
        write_text(docs / "browser_filter_checks.md", browser_checklist(evidence))
        page = review_html(evidence, rows, gaps, m3)
        if "{{" in page:
            raise ValueError("Unresolved HTML template tokens")
        for target in re.findall(r'<a href="([^"]+)">', page):
            resolved = posixpath.normpath(posixpath.join("week-11/reports", target))
            if resolved not in FILES or not (ROOT / resolved).is_file():
                raise ValueError(f"Review link missing from archive allowlist: {resolved}")
        write_text(reports / "client_review.html", page)

        stage = "Protected evidence and private-data boundary"
        require_m3(ROOT)
        if any(sha256(path.read_bytes()) != original for path, original in before.items()):
            raise ValueError("Existing M3 evidence changed")
        identifiers = {
            row["lead_id"].encode("utf-8")
            for file in ("p207_leads.csv", "p207_new_leads_to_score.csv")
            for row in read_csv(ROOT / "data/raw" / file)
        }

        stage = "Verified Week 11 review ZIP"
        archive = create_review_zip(ROOT, identifiers)
        status = {
            "status": "PASS", "official_technical_criteria_met": 5,
            "official_technical_criteria_total": 5, "m4_unit_tests_passed": unit_count,
            "prior_m3_regression_tests_passed": m3["regression_tests_passed"],
            "consolidated_notebook": notebook,
            "top_three_gaps": [{"priority": gap["priority"], "status": gap["status"],
                                "gap": gap["gap"]} for gap in gaps],
            "prior_evidence_unchanged": True, "submission": archive,
            "week09_peer_review": "PENDING unless genuine feedback separately provided",
            "week11_mentor_review": "PENDING actual review",
            "manual_browser_filter_review": "PENDING manual interaction evidence",
            "live_feature_timing_and_outcomes": "UNVERIFIED; requires operational data",
            "portal_submission": "PENDING external upload",
        }
        print(f"Week 11 M4: PASS | {unit_count} unit tests | 5/5 technical criteria")
        print(f"Review archive: {archive['path']} | {archive['entries']} files | {archive['bytes']:,} bytes (<10 MB)")
        print("Technical gap closure completed; real peer/mentor review, browser checks and portal upload remain pending.")
    except Exception as exc:
        status = {"status": "FAIL", "stage": stage, "reason": f"{type(exc).__name__}: {exc}"}
        print(f"Week 11 M4: FAIL | {stage}: {exc}", flush=True)
    save_json(status_path, status)
    print(f"Status: {status_path.relative_to(ROOT)}")
    return 0 if status["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
