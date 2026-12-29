"""Complete the final technical handoff without retraining, publishing or Git writes."""

import argparse
import importlib.metadata
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for week in range(4,13):
    sys.path.insert(0,str(ROOT/f"week-{week:02d}/src"))
sys.path.insert(0,str(ROOT/"week-12/scripts"))

from leadloom_final.final_checks import (
    browser_qa, command, digest, protected_snapshot, read_json, regression, rerender_dashboard,
    rerun_notebook, save_json, verify_m4_archive, verify_m6_artifacts, write_text,
)
from leadloom_final.handoff import (
    CRM, COVER, MANIFEST, cover_html, package, require, verify_archive,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorized-crm", action="store_true",
                        help="Assert explicit recipient authorization and create a separate PRIVATE local "
                             "archive outside this Git repository; never uploads")
    args = parser.parse_args()
    reports = ROOT/"week-12/reports"
    reports.mkdir(parents=True,exist_ok=True)
    status_path = reports/"week12_m7_status.json"
    stage = "Environment preflight"
    status = None
    try:
        require((ROOT/".git").exists(),"Run in the original repository")
        require(sys.version_info[:2] == (3,11),"Use the existing Python 3.11 environment")
        require(shutil.which("node") is not None,"Node.js required for dashboard QA")
        code, pip_output = command([sys.executable,"-m","pip","check"],ROOT,timeout=60)
        require(code==0,"pip check failed: "+pip_output.strip())
        code, pytest_version = command([sys.executable,"-m","pytest","--version"],ROOT,timeout=60)
        require(code==0,"pytest is not available in the active environment")
        code, node_version = command(["node","--version"],ROOT,timeout=60)
        require(code==0,"Node version check failed")
        versions = {n:importlib.metadata.version(n) for n in
                    ("numpy","scikit-learn","joblib","nbformat","nbclient","ipykernel","pytest")}
        runtime = {"python":sys.version.split()[0],"node":node_version.strip(),
                   "python_packages":versions,"pip_check":"PASS"}
        print("M7 preflight: PASS | Python, dependencies, pytest, Node",flush=True)

        stage = "Prior evidence and archives"
        before = protected_snapshot(ROOT)
        from leadloom_integration.review import require_m3
        from leadloom_integration.verification import verify_week10_archive
        evidence, _, _ = require_m3(ROOT)
        prior10 = verify_week10_archive(ROOT)
        prior11 = verify_m4_archive(ROOT)
        m6 = verify_m6_artifacts(ROOT)
        crm = evidence["frozen_model"]["new_leads_predicted_only"]
        require(crm["records"]==crm["unique_ids"]==5000
                and crm["classification_metrics_applicable"] is False
                and digest(ROOT/CRM)==crm["export_sha256"],"Frozen CRM export changed")
        print("M7 prior evidence, Week 10/11 archives, M5/M6 and CRM: PASS",flush=True)

        stage = "Real-kernel consolidated notebook reproduction"
        print("Re-executing the consolidated notebook into a temporary directory...",flush=True)
        notebook = rerun_notebook(ROOT)
        print("Notebook reproduction: PASS | 7 executed code cells, zero errors",flush=True)

        stage = "Final dashboard data and render reproduction"
        dashboard, ids = rerender_dashboard(ROOT)
        print("Final dashboard data and HTML reproduced exactly: PASS",flush=True)

        stage = "Regression suites"
        suites, logs = regression(ROOT)
        total = sum(row["passed_tests"] for row in suites)
        write_text(reports/"m7_regression_test_results.txt",logs)
        save_json(reports/"m7_regression_results.json",
                  {"suites":suites,"total_passed":total,"isolated_snapshot":True,
                   "status":"PASS" if len(suites)==12 and all(r["status"]=="PASS" for r in suites) else "FAIL"})
        require(len(suites)==12 and all(r["status"]=="PASS" for r in suites),
                "One or more weekly suites failed; inspect m7_regression_test_results.txt")

        stage = "JavaScript regression"
        code, js = command(["node","--test","week-12/tests/test_dashboard_core.cjs"],ROOT)
        write_text(reports/"m7_javascript_test_results.txt",js)
        match = re.search(r"\bpass\s+(\d+)\b",js)
        require(code==0 and match and int(match.group(1))==4,"JavaScript regression failed")
        print("JavaScript regression: PASS | 4 tests",flush=True)

        stage = "Fresh browser QA"
        browser = browser_qa(ROOT,reports)
        print("Fresh browser QA: PASS | 60 filter combinations; zero console errors",flush=True)

        stage = "Original evidence integrity and final technical evidence"
        require(before == protected_snapshot(ROOT),"Original evidence changed during reproduction")
        verify_m6_artifacts(ROOT)
        require_m3(ROOT)
        t=evidence["frozen_model"]["historical_test"]
        reproducibility = {
            "status":"PASS", "runtime":runtime, "prior_week10_archive_verified":prior10["verified"],
            "prior_week11_archive_verified":prior11["verified"],
            "m6":m6, "consolidated_notebook_rerun":notebook,
            "dashboard_reproduced":dashboard, "regression_python_suites":len(suites),
            "regression_python_tests_passed":total, "javascript_tests_passed":4,
            "fresh_browser_filter_combinations_checked":browser["filter_combinations_checked"],
            "browser_console_errors":browser["console_errors"],
            "original_evidence_unchanged":True,
            "official_technical_criteria":{"met":5,"total":5,"historical_test_auc":t["roc_auc"],
                                           "historical_test_fpr":t["fpr"],"inclusive_score_threshold":60},
            "crm_local_verification":{"records":crm["records"],"unique_ids":crm["unique_ids"],
                                      "sha256":crm["export_sha256"],"path":CRM,
                                      "new_leads_have_observed_outcomes":False},
            "limitations":{"synthetic_data":True,"external_publication":"Local HTML only",
                           "peer_mentor_review":"PENDING actual feedback",
                           "presentation_rehearsal":"PENDING actual session",
                           "native_powerpoint_open":"PENDING local user check",
                           "reflection":"DRAFT; personalize before submitting",
                           "feature_timing_and_live_outcomes":"UNVERIFIED",
                           "portal_submission":"PENDING external upload"},
        }
        save_json(reports/"m7_reproducibility.json",reproducibility)
        (ROOT/COVER).write_bytes(cover_html(False).encode("utf-8"))
        stage = "Verified aggregate-only final client package"
        destination=ROOT/"submissions/LeadLoom_AI_Week_12.zip"
        id_bytes = {i.encode("utf-8") for i in ids if i}
        final = package(ROOT,id_bytes,destination,False)
        manifest=final.pop("manifest")
        (ROOT/MANIFEST).write_bytes((json.dumps(manifest,indent=2)+"\n").encode("utf-8"))
        # Manifest bytes outside and inside the ZIP must agree.
        import zipfile
        with zipfile.ZipFile(destination) as archive:
            require(archive.read(MANIFEST)==(ROOT/MANIFEST).read_bytes(),"External manifest differs")
        verify_archive(destination)
        print(f"Week 12 archive: PASS | {final['entries']} files | {final['bytes']:,} bytes (<10 MB)",flush=True)

        authorized = {"status":"NOT CREATED; explicit recipient authorization not asserted",
                      "crm_export_local_path":CRM}
        if args.authorized_crm:
            stage = "Explicitly authorized private client package"
            private_dest=ROOT.parent/"LeadLoom_AI_Week_12_AUTHORIZED_ONLY.zip"
            require(not private_dest.exists(),"Private package already exists; review/remove it explicitly")
            private = package(ROOT,id_bytes,private_dest,True)
            private.pop("manifest")
            authorized={"status":"LOCAL ONLY; recipient authorization asserted by operator",
                        "path":str(private_dest),"verified":True,
                        "bytes":private["bytes"],"entries":private["entries"],
                        "sha256":private["sha256"],"row_level_crm_included":True,
                        "upload":"NOT PERFORMED"}
            print("Separate authorized-only archive created outside repository; do not commit/publish.",flush=True)
        require(before == protected_snapshot(ROOT),"Protected prior files changed during packaging")
        status={"status":"PASS","official_technical_criteria":"5/5",
                "regression_python_suites":len(suites),"regression_python_tests_passed":total,
                "javascript_tests_passed":4,"fresh_browser_checks":60,"browser_console_errors":0,
                "notebook_rerun":{"executed":True,"code_cells":7,"error_outputs":0},
                "final_dashboard_reproduced":True,"m6_artifacts_verified":True,
                "prior_week10_archive_verified":True,"prior_week11_archive_verified":True,
                "original_evidence_unchanged":True,
                "submission":{"path":destination.relative_to(ROOT).as_posix(),"zip_sha256":final["sha256"],**final},
                "authorized_crm_package":authorized,
                "human_review":"PENDING genuine peer/mentor feedback",
                "presentation_rehearsal":"PENDING actual session",
                "presentation_native_powerpoint_open":"PENDING local user check",
                "reflection":"DRAFT; personalize before submission",
                "public_dashboard_publication":"PENDING if required; local HTML ready",
                "portal_submission":"PENDING external upload",
                "git":"Not staged, committed or pushed by M7"}
        print(f"Week 12 M7: PASS | {len(suites)} Python suites | {total} tests | 5/5 technical criteria",flush=True)
    except Exception as exc:
        status={"status":"FAIL","stage":stage,"reason":f"{type(exc).__name__}: {exc}",
                "note":"Do not treat any preexisting archive as a new verified release; inspect the failed gate."}
        print(f"Week 12 M7: FAIL | {stage}: {exc}",flush=True)
    save_json(status_path,status)
    print(f"Status: {status_path.relative_to(ROOT)}")
    return 0 if status["status"]=="PASS" else 1


if __name__=="__main__":
    raise SystemExit(main())
