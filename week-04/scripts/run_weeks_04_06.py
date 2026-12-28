"""Run the official Weeks 4–6 in order, fail fast, package verified milestones."""

import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]


def run(args, cwd, log=None):
    result = subprocess.run([sys.executable, *args], cwd=cwd, text=True,
                            capture_output=True)
    print(result.stdout, end="")
    print(result.stderr, end="")
    if log:
        log.write_text(result.stdout + result.stderr, encoding="utf-8")
    result.check_returncode()


def package(week):
    folder = ROOT / f"week-{week:02}"
    destination = ROOT / "submissions" / f"LeadLoom_AI_Week_{week:02}.zip"
    destination.parent.mkdir(exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc", ".pyo", ".joblib", ".zip", ".db", ".sqlite"}:
                archive.write(path, path.relative_to(ROOT))
    with ZipFile(temporary) as archive:
        if archive.testzip():
            raise ValueError(f"Invalid archive: {temporary}")
    temporary.replace(destination)
    print(f"Submission ready: {destination}")


def main():
    run(["-m", "pip", "check"], ROOT)
    for week in (4, 5, 6):
        folder = ROOT / f"week-{week:02}"
        print(f"\n=== WEEK {week} ===")
        run([str(folder / "scripts" / f"run_week{week:02}.py")], folder)
        run([str(ROOT / "week-04/scripts/build_evidence.py"), "--week", str(week)], folder)
        run(["-m", "unittest", "discover", "-s", "tests", "-v"], folder,
            folder / "reports/test_results.txt")
        if week == 4:
            result = json.loads((folder / "reports/model_metrics.json").read_text(encoding="utf-8"))
            if not result["acceptance"]["test_auc_at_least_0_72"]:
                raise SystemExit("Week 4 AUC acceptance not met; stop before submission")
        if week == 6:
            result = json.loads((folder / "reports/deep_dive.json").read_text(encoding="utf-8"))
            if not result["all_checks_met"]:
                raise SystemExit("Week 6 acceptance checklist not satisfied")
    run(["-m", "pip", "check"], ROOT)
    for week in (4, 5, 6):
        package(week)
    print("PASS: Weeks 4–6 ran, evidence generated, tests passed and separate submission ZIPs created.")
    print("Review results before portal submission or Git staging.")

if __name__ == "__main__":
    main()
