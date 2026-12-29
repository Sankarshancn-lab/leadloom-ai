"""Generate and verify the final aggregate-only dashboard, then exercise it in a local browser."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for week in (10, 11, 12):
    sys.path.insert(0, str(ROOT / f"week-{week:02d}/src"))

from leadloom_fpr.submission import sha256, write_text
from leadloom_integration.review import require_m3
from leadloom_final.data import build_dashboard_payload, verify_m4
from leadloom_final.render import write_dashboard


def save_json(path: Path, value) -> None:
    write_text(path, json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + "\n")


def command(args, log: Path, timeout=180) -> str:
    completed = subprocess.run(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False)
    print(completed.stdout, flush=True)
    write_text(log, completed.stdout)
    if completed.returncode:
        raise RuntimeError(f"Command failed; see {log.relative_to(ROOT)}")
    return completed.stdout


def main() -> int:
    reports = ROOT / "week-12/reports"
    reports.mkdir(parents=True, exist_ok=True)
    status_path = reports / "week12_m5_status.json"
    stage = "Prior acceptance and aggregate filter data"
    status = None
    try:
        payload, ids = build_dashboard_payload(ROOT)
        data_path = reports / "dashboard_data.json"
        save_json(data_path, payload)
        page = write_dashboard(ROOT, payload, ids)
        print(f"Dashboard generated: {page.relative_to(ROOT)}", flush=True)
        print("All filter aggregates, original ROC curve and earlier acceptance evidence reconciled.", flush=True)

        stage = "Python unit tests"
        text = command([sys.executable, "-m", "unittest", "discover", "-s", "week-12/tests", "-v"],
                       reports / "m5_python_test_results.txt")
        count = re.search(r"Ran (\d+) tests?", text)
        if not count or int(count.group(1)) == 0:
            raise ValueError("No Python dashboard tests executed")
        py_count = int(count.group(1))

        stage = "JavaScript unit tests"
        text = command(["node", "--test", "week-12/tests/test_dashboard_core.cjs"],
                       reports / "m5_javascript_test_results.txt")
        count = re.search(r"\bpass\s+(\d+)\b", text)
        if not count or int(count.group(1)) == 0:
            raise ValueError("No JavaScript tests executed")
        js_count = int(count.group(1))

        stage = "Real browser filter, export and responsive QA"
        print("Checking the dashboard in a temporary local Edge/Chrome browser profile...", flush=True)
        command(["node", "week-12/scripts/browser_check.cjs", str(page), str(reports)],
                reports / "m5_browser_test_results.txt", timeout=240)
        browser = json.loads((reports / "week12_browser_checks.json").read_text(encoding="utf-8"))
        if browser["status"] != "PASS":
            raise ValueError("Real browser QA did not pass")
        expected_cases = sum((len(d["groups"])+1)*len(payload["scoring"]["priorities"])
                             for d in payload["scoring"]["dimensions"].values())
        if browser["filter_combinations_checked"] != expected_cases:
            raise ValueError("Browser filter coverage is incomplete")
        require_m3(ROOT)
        verify_m4(ROOT)

        status = {"status": "PASS", "dashboard": page.relative_to(ROOT).as_posix(),
                  "dashboard_sha256": sha256(page.read_bytes()), "aggregate_payload_sha256": sha256(data_path.read_bytes()),
                  "python_tests_passed": py_count, "javascript_tests_passed": js_count,
                  "browser": browser, "original_evidence_unchanged": True,
                  "official_technical_criteria": "5/5",
                  "external_publication": "Local self-contained HTML only",
                  "human_review": "Pending genuine feedback; no reviewer approval asserted"}
        print(f"Week 12 M5: PASS | {py_count} Python tests, {js_count} JS tests, {expected_cases} real browser filter combinations")
    except Exception as exc:
        status = {"status": "PARTIAL" if stage == "Real browser filter, export and responsive QA" else "FAIL",
                  "stage": stage, "reason": f"{type(exc).__name__}: {exc}"}
        print(f"Week 12 M5: {status['status']} | {stage}: {exc}", flush=True)
    save_json(status_path, status)
    print(f"Status: {status_path.relative_to(ROOT)}")
    return 0 if status["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
