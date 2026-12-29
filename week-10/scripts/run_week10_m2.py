"""Produce the Week 10 report, executed notebook and verified submission ZIP."""

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for source in ("week-04/src", "week-07/src", "week-10/src"):
    sys.path.insert(0, str(ROOT / source))

from leadloom_fpr.notebook import execute_notebook
from leadloom_fpr.reporting import insights_markdown, percent, render_html, validate_evidence
from leadloom_fpr.submission import create_submission, write_text


def acceptance_csv(evidence: dict) -> str:
    t = evidence["historical_test"]
    records = evidence["new_leads_predicted_only"]["records"]
    rows = [
        ("FPR <25% at score 60", percent(t["fpr"], 6), "MET",
         "reports/frozen_model_validation.json; reports/week_10_evidence.html"),
        ("Cleaned data and analysis", "Raw SQL and disjoint cohorts reconciled", "MET",
         "reports/frozen_model_validation.json; notebooks/week_10_analysis.ipynb"),
        ("Working evidence and question-labelled visuals", "Report plus executed notebook", "MET",
         "reports/week_10_evidence.html; notebooks/week_10_analysis.ipynb"),
        ("New reference scoring data", f"{records} unlabelled leads independently reconciled", "MET",
         "reports/frozen_model_validation.json"),
        ("Short written insights note", "Findings, trade-off, actions, limitations", "MET",
         "docs/insights_note.md"),
        ("Portal submission", "Not performed by this script", "PENDING",
         "Submit generated ZIP manually"),
    ]
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("criterion", "result", "status", "evidence_relative_to_week_10"))
    writer.writerows(rows)
    return output.getvalue()


def main() -> int:
    reports = ROOT / "week-10" / "reports"
    status = reports / "week10_m2_status.json"
    stage = "read M1 evidence"
    try:
        evidence = json.loads((reports / "frozen_model_validation.json").read_text(encoding="utf-8"))
        validate_evidence(evidence)

        stage = "automated tests"
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "week-10/tests", "-v"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", check=False,
        )
        print(result.stdout, flush=True)
        write_text(reports / "test_results.txt", result.stdout)
        if result.returncode:
            raise RuntimeError(f"Week 10 tests exited with code {result.returncode}")

        stage = "real Jupyter notebook execution"
        print("Executing the notebook in the active Python kernel...", flush=True)
        notebook = execute_notebook(ROOT, ROOT / "week-10/notebooks/week_10_analysis.ipynb")
        print(f"Notebook: PASS | executed {notebook['code_cells']} code cells", flush=True)

        stage = "generate report and insights"
        report = render_html(evidence)
        # Adjacent closing CSS braces are legitimate; opening template tokens are not.
        if not report.startswith("<!DOCTYPE html>") or "{{" in report:
            raise ValueError("Unresolved report template or invalid document")
        write_text(reports / "week_10_evidence.html", report)
        write_text(ROOT / "week-10/docs/insights_note.md", insights_markdown(evidence))
        write_text(reports / "acceptance_checklist.csv", acceptance_csv(evidence))

        stage = "verified submission archive"
        package = create_submission(ROOT)
        t = evidence["historical_test"]
        final = {
            "status": "PASS",
            "historical_test_fpr": t["fpr"], "score_threshold": t["score_threshold"],
            "strict_target_met": True, "all_week10_unit_tests_passed": True,
            "notebook": notebook, "submission": package,
            "analytical_deliverables_complete": True,
            "portal_submission": "PENDING external upload",
            "external_peer_review": "Not resolved by Week 10",
        }
        print(f"Week 10 M2: PASS\nFPR at score 60: {t['fpr']:.6%}")
        print(f"HTML report: week-10/reports/week_10_evidence.html")
        print(f"Submission ZIP: {package['path']}")
        print(f"Verified archive: {package['entries']} files | {package['bytes']:,} bytes (<10 MB)")
        print("Portal submission is not automatically performed.")
    except Exception as exc:
        final = {"status": "FAIL", "stage": stage, "reason": f"{type(exc).__name__}: {exc}"}
        print(f"Week 10 M2: FAIL | {stage}: {exc}", flush=True)
    write_text(status, json.dumps(final, indent=2, allow_nan=False) + "\n")
    print(f"Status evidence: {status.relative_to(ROOT)}")
    return 0 if final["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
