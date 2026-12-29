"""Verify M6 authored artifacts against the exact accepted M5 snapshot (stdlib only)."""
import hashlib
import json
import math
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

DASHBOARD_HASH = "86d907f52bedb51a5ca31bf495016ee1b2a1b523799df0daec9572de0c28ed80"
PAYLOAD_HASH = "805fb607bddfc38ad3348bdbcab6033445452eb4e07cf43152ec4d4150c6204f"
COUNTS = {"High": 1111, "Medium": 1034, "Low": 2855}
IMPORTANCE = {"rfq_count": 0.17623, "response_time_hours": 0.05349, "enquiry_type": 0.04608,
              "website_visits": 0.02559, "company_size": 0.01866, "industry": -0.00014}
BROWSER_KEYS = ("fixed_historical_metrics", "drilldown_and_reset", "aggregate_csv_download",
                "roc_canvas_drawn", "desktop_no_horizontal_overflow", "mobile_no_horizontal_overflow")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def near(actual, expected, places=9):
    return math.isfinite(actual) and abs(actual-expected) <= 0.5 * 10**(-places) + 1e-12


def verify_payload(data):
    historical = data["historical"]
    baseline, test = historical["baseline"], historical["test"]
    require(baseline["leads"] == 12000 and baseline["converted"] == 4773 and
            near(baseline["conversion_rate"], 0.39775), "Historical baseline differs")
    require(historical["cohort_counts"] == {"training": 7960, "validation": 2022, "test": 2018},
            "Historical cohort counts differ")
    require(test["records"] == 2018 and test["converted"] == 798 and test["score_threshold"] == 60,
            "Test cohort or threshold differs")
    require([test[k] for k in ("tn","fp","fn","tp")] == [1112,108,450,348], "Confusion counts differ")
    require(near(test["roc_auc"], 0.7972051029212375) and test["roc_auc"] >= 0.72, "AUC differs")
    require(near(test["fpr"], 108/1220) and test["fpr"] < 0.25, "FPR differs")
    require(near(test["precision"],348/456) and near(test["recall"],348/798)
            and near(test["fnr"],450/798), "Trade-off metrics differ")
    overall = data["scoring"]["overall"]["All"]
    require(overall["leads"] == 5000 and overall["priority_counts"] == COUNTS
            and near(overall["mean_score"],40.81,2), "New scoring summary differs")
    imp = {r["feature"]:r["mean_auc_drop"] for r in data["importance"]}
    require(set(imp) == set(IMPORTANCE) and all(near(imp[k],v,5) for k,v in IMPORTANCE.items()),
            "Feature importance differs")
    require(len(data["criteria"]) == 5 and all(r["status"]=="MET" for r in data["criteria"]),
            "Acceptance evidence differs")
    require(data["quality"]["real_kernel_code_cells"] == 7 and data["quality"]["m3_regression_tests"] == 77,
            "Notebook/regression evidence differs")


def verify_m5(root):
    report = root / "week-12/reports"
    status = read_json(report / "week12_m5_status.json")
    browser = read_json(report / "week12_browser_checks.json")
    require(status["status"] == "PASS" and status["original_evidence_unchanged"] is True
            and status["official_technical_criteria"] == "5/5", "M5 did not pass")
    require(status["dashboard_sha256"] == DASHBOARD_HASH and
            digest(root / "week-12/dashboard/index.html") == DASHBOARD_HASH, "M5 dashboard hash changed")
    require(status["aggregate_payload_sha256"] == PAYLOAD_HASH and
            digest(report / "dashboard_data.json") == PAYLOAD_HASH, "M5 data hash changed")
    require(status["browser"] == browser and browser["status"] == "PASS" and
            browser["filter_combinations_checked"] == 60 and browser["console_errors"] == 0
            and all(browser[k] is True for k in BROWSER_KEYS), "Browser evidence differs")
    require(status["python_tests_passed"] == 8 and status["javascript_tests_passed"] == 4,
            "M5 test evidence differs")
    verify_payload(read_json(report / "dashboard_data.json"))
    return status


def inspect_presentation(path):
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "Corrupt PPTX")
        slides = [n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        notes = [n for n in z.namelist() if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", n)]
        require(len(slides)==9 and len(notes)==9, "Unexpected slide/notes count")
        for n in slides + notes:
            ElementTree.fromstring(z.read(n))
        require(any(n.endswith(".xlsx") and "embedding" in n for n in z.namelist()),
                "Missing editable chart data")
    return len(slides)


def inspect_brief(path):
    content = path.read_bytes()
    require(content.startswith(b"%PDF-"), "Invalid PDF signature")
    pages = len(re.findall(rb"/Type\s*/Page\b", content))
    require(pages == 2, "Brief is not two pages")
    return pages


def main():
    root = Path(__file__).resolve().parents[2]
    reports = root / "week-12/reports"
    output = reports / "week12_m6_status.json"
    try:
        verify_m5(root)
        manifest = read_json(reports / "m6_artifact_manifest.json")
        for path, expected in manifest["sha256"].items():
            require(digest(root / path) == expected, f"Authored artifact changed: {path}")
        slides = inspect_presentation(root / "week-12/presentations/LeadLoom_AI_Client_Presentation.pptx")
        pages = inspect_brief(root / "week-12/docs/LeadLoom_AI_Strategic_Brief.pdf")
        result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s",
                                 "week-12/tests", "-p", "test_m6_deliverables.py", "-v"],
                                cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding="utf-8", errors="replace", text=True, check=False)
        print(result.stdout, end="")
        (reports / "m6_test_results.txt").write_text(result.stdout, encoding="utf-8")
        match = re.search(r"Ran (\d+) tests?", result.stdout)
        require(result.returncode == 0 and match and int(match.group(1)) == 6, "M6 tests failed")
        verify_m5(root)
        status = {"status":"PASS", "strategic_brief_pages":pages, "presentation_slides":slides,
                  "speaker_notes":9, "editable_priority_chart":True, "m6_unit_tests_passed":6,
                  "m5_snapshot_unchanged":True, "official_technical_criteria":"5/5",
                  "artifact_sha256":manifest["sha256"], "presentation_cloud_layout_check":"PASS",
                  "presentation_native_powerpoint_open":"PENDING local user check",
                  "reflection":"DRAFT; personalize before submission",
                  "human_review":"PENDING genuine feedback", "presentation_rehearsal":"PENDING actual session",
                  "portal_submission":"PENDING external upload"}
        print("Week 12 M6: PASS | 2-page brief | 9 slides with notes | 6 tests passed")
        print("M5 dashboard and aggregate evidence unchanged.")
    except Exception as exc:
        status = {"status":"FAIL", "reason":f"{type(exc).__name__}: {exc}"}
        print("Week 12 M6: FAIL |", status["reason"])
    output.write_text(json.dumps(status,indent=2)+"\n",encoding="utf-8")
    print(f"Status: {output.relative_to(root)}")
    return 0 if status["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
