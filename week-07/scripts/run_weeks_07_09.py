"""Run Weeks 7–9 in order, validate outputs and prepare local submission archives."""
import os
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]


def run(args, cwd, log=None):
    outcome = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True,
                             text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING":"utf-8"})
    print(outcome.stdout, end="")
    print(outcome.stderr, end="")
    if log:
        log.write_text(outcome.stdout + outcome.stderr, encoding="utf-8")
    outcome.check_returncode()


def package(week):
    folder = ROOT / f"week-{week:02}"
    output = ROOT / "submissions" / f"LeadLoom_AI_Week_{week:02}.zip"
    output.parent.mkdir(exist_ok=True)
    temporary = output.with_suffix(".tmp")
    with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
        for file in sorted(folder.rglob("*")):
            if file.is_file() and "__pycache__" not in file.parts and file.suffix not in {".pyc", ".pyo", ".joblib", ".db", ".sqlite", ".zip"}:
                archive.write(file, file.relative_to(ROOT))
        if week == 7:
            archive.write(ROOT / "artifacts/crm_lead_scores.csv", "week-07/deliverables/crm_lead_scores.csv")
    with ZipFile(temporary) as archive:
        if archive.testzip():
            raise ValueError("Archive integrity failed")
    temporary.replace(output)
    print("Submission archive:", output)


def main():
    run(["-m", "pip", "check"], ROOT)
    for week in (7, 8, 9):
        folder = ROOT / f"week-{week:02}"
        print(f"\n=== WEEK {week} ===")
        run([str(folder / "scripts" / f"run_week{week:02}.py")], folder)
        run([str(ROOT / "week-07/scripts/build_evidence_07_09.py"), "--week", str(week)], folder)
        run(["-m", "unittest", "discover", "-s", "tests", "-v"], folder, folder / "reports/test_results.txt")
    run(["-m", "pip", "check"], ROOT)
    for week in (7,8,9):
        package(week)
    print("PASS: Weeks 7–9 technical workflow, notebooks and submission ZIPs generated.")
    print("PENDING: Week 9 external peer review, local dashboard visual review and Git/portal submission.")
    print("Do not stage artifacts/ or submissions/ ZIP files.")


if __name__ == "__main__":
    main()
