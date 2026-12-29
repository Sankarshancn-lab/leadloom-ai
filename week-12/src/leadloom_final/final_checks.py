"""Read-only prior evidence checks and isolated reruns of all weekly tests."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from .handoff import sha, require, LIMIT

WEEK11_MANIFEST = "week-11/reports/review_submission_manifest.json"


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(path.suffix + ".tmp")
    pending.write_text(text, encoding="utf-8")
    pending.replace(path)


def save_json(path, value):
    write_text(path, json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + "\n")


def protected_snapshot(root):
    """Capture prior files, excluding generated caches and M7 output. Never hash .venv/.git."""
    roots = [root / f"week-{week:02d}" for week in range(1,12)] + [root/"data", root/"artifacts"]
    exclude = {"__pycache__", ".pytest_cache", ".ruff_cache", ".venv"}
    files = {}
    for folder in roots:
        require(folder.is_dir(), f"Missing prior folder: {folder.name}")
        for path in folder.rglob("*"):
            if path.is_file() and not exclude.intersection(path.relative_to(root).parts) and path.suffix != ".pyc":
                files[path.relative_to(root).as_posix()] = digest(path)
    for name in ("LeadLoom_AI_Week_10.zip", "LeadLoom_AI_Week_11.zip"):
        p = root/"submissions"/name
        files[p.relative_to(root).as_posix()] = digest(p)
    for path in ("week-12/dashboard/index.html", "week-12/reports/dashboard_data.json",
                 "week-12/reports/week12_m5_status.json", "week-12/reports/week12_browser_checks.json",
                 "week-12/reports/week12_m6_status.json", "week-12/reports/m6_artifact_manifest.json"):
        files[path] = digest(root/path)
    m6 = read_json(root/"week-12/reports/m6_artifact_manifest.json")
    for path in m6["sha256"]:
        files[path] = digest(root/path)
    return files


def verify_m4_archive(root):
    status = read_json(root/"week-11/reports/week11_m4_status.json")
    expected = status["submission"]
    path = root/"submissions/LeadLoom_AI_Week_11.zip"
    require(status["status"] == "PASS" and expected["verified"] and
            path.stat().st_size == expected["bytes"] < LIMIT and digest(path) == expected["zip_sha256"],
            "Week 11 archive changed")
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(archive.testzip() is None and len(names) == len(set(names)) == expected["entries"],
                "Week 11 archive fails integrity")
        manifest = json.loads(archive.read(WEEK11_MANIFEST))
        records = manifest["files"]
        require({r["path"] for r in records} | {WEEK11_MANIFEST} == set(names),
                "Week 11 archive manifest differs")
        for row in records:
            member = archive.read(row["path"])
            require(len(member) == row["bytes"] and sha(member) == row["sha256"]
                    and member == (root/row["path"]).read_bytes(), "Week 11 evidence changed: " + row["path"])
        require(archive.read(WEEK11_MANIFEST) == (root/WEEK11_MANIFEST).read_bytes(),
                "Week 11 manifest changed")
    return {"bytes": expected["bytes"], "sha256": expected["zip_sha256"], "entries": expected["entries"],
            "verified": True}


def verify_m6_artifacts(root):
    # Only import previously verified local script. This does not rerun M6 or update its status.
    from run_week12_m6 import verify_m5, inspect_brief, inspect_presentation

    verify_m5(root)
    folder = root/"week-12/reports"
    status = read_json(folder/"week12_m6_status.json")
    manifest = read_json(folder/"m6_artifact_manifest.json")
    require(status["status"] == "PASS" and status["m6_unit_tests_passed"] == 6
            and status["artifact_sha256"] == manifest["sha256"], "M6 status or artifact manifest differs")
    for path, expected in manifest["sha256"].items():
        require(digest(root/path) == expected, "M6 authored artifact changed: " + path)
    brief = inspect_brief(root/"week-12/docs/LeadLoom_AI_Strategic_Brief.pdf")
    deck = inspect_presentation(root/"week-12/presentations/LeadLoom_AI_Client_Presentation.pptx")
    require(brief == status["strategic_brief_pages"] == 2 and
            deck == status["presentation_slides"] == status["speaker_notes"] == 9,
            "M6 deliverable counts differ")
    return {"pages": brief, "slides": deck, "verified": True, "artifact_hashes": manifest["sha256"]}


def sanitize(output, replacements):
    for source, target in replacements:
        if source:
            output = re.sub(re.escape(source), lambda _: target, output, flags=re.I)
            output = re.sub(re.escape(source.replace("\\","/")), lambda _: target, output, flags=re.I)
    return output


def command(args, cwd, timeout=300, env=None, replacements=()):
    completed = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               encoding="utf-8", errors="replace", text=True, timeout=timeout, check=False)
    output = sanitize(completed.stdout, replacements)
    return completed.returncode, output


def regression(root):
    """Copy project files locally, then run each suite without mutating original evidence."""
    suites, logs = [], []
    with tempfile.TemporaryDirectory(prefix="leadloom-final-regression-") as temp:
        snapshot = Path(temp)
        ignores = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache", ".ruff_cache", ".venv")
        for name in ("data", "artifacts", "submissions", *(f"week-{n:02d}" for n in range(1,13))):
            require((root/name).is_dir(), f"Snapshot source directory missing: {name}")
            shutil.copytree(root/name, snapshot/name, ignore=ignores)
        for name in (".gitignore", "pyproject.toml", "pytest.ini", "setup.cfg"):
            if (root/name).is_file():
                shutil.copy2(root/name, snapshot/name)
        for week in range(1,13):
            name = f"week-{week:02d}"
            require((snapshot/name/"tests").is_dir(), f"Missing test directory: {name}")
            locations = [snapshot / f"week-{n:02d}" / location for n in range(week,0,-1)
                         for location in ("src", "", "scripts")]
            env = os.environ.copy()
            env["PYTHONPATH"] = os.pathsep.join(str(p) for p in locations if p.is_dir())
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            print(f"Running {name} regression suite in isolated snapshot...", flush=True)
            code, output = command([sys.executable,"-m","pytest","-q","--disable-warnings","-p","no:cacheprovider",
                                    f"{name}/tests"], snapshot, timeout=300, env=env,
                                   replacements=((str(snapshot),"<SNAPSHOT>"),(str(root),"<REPO>"),
                                                 (str(Path.home()),"<HOME>")))
            matches = re.findall(r"\b(\d+) passed\b", output)
            count = int(matches[-1]) if matches else 0
            status = "PASS" if code == 0 and count > 0 else "FAIL"
            suites.append({"week":name,"status":status,"passed_tests":count,"returncode":code})
            logs.append(f"=== {name} | {status} ===\n{output.strip()}")
            print(f"{name}: {status} | {count} passed", flush=True)
    return suites, "\n\n".join(logs)+"\n"


def rerun_notebook(root):
    """Execute a new consolidated notebook in a temporary destination, preserve original."""
    import nbformat
    from leadloom_integration.client_notebook import execute_consolidated

    original = root/"week-11/notebooks/week_11_consolidated.ipynb"
    before = digest(original)
    existing = nbformat.read(original, as_version=4)
    nbformat.validate(existing)
    with tempfile.TemporaryDirectory(prefix="leadloom-m7-notebook-") as folder:
        destination = Path(folder)/"reproduced.ipynb"
        status = execute_consolidated(root,destination)
        fresh = nbformat.read(destination,as_version=4)
        # Compare analysis and narrative source, not random notebook IDs or output timing.
        original_cells = [(c.cell_type,c.source) for c in existing.cells]
        fresh_cells = [(c.cell_type,c.source) for c in fresh.cells]
        require(original_cells == fresh_cells, "Reproduced notebook source differs")
        require(status["executed"] and status["code_cells"] == 7 and status["error_outputs"] == 0,
                "Notebook rerun failed")
    require(before == digest(original), "Original consolidated notebook changed")
    return {**status,"original_sha256":before,"source_cells_reconciled":True,"original_unchanged":True}


def rerender_dashboard(root):
    from leadloom_final.data import build_dashboard_payload
    from leadloom_final.render import render_page
    from leadloom_integration.aggregates import compare

    payload, identifiers = build_dashboard_payload(root)
    compare(payload,read_json(root/"week-12/reports/dashboard_data.json"),"fresh final dashboard payload")
    original = root/"week-12/dashboard/index.html"
    require(render_page(root,payload,identifiers) == original.read_text(encoding="utf-8"),
            "Reproduced dashboard HTML differs")
    return {"regenerated_match":True,"sha256":digest(original),"aggregate_only":True}, identifiers


def browser_qa(root,reports):
    """Run fresh headless browser tests with original dashboard and temporary outputs."""
    with tempfile.TemporaryDirectory(prefix="leadloom-m7-browser-") as folder:
        temp = Path(folder)
        code, text = command(["node","week-12/scripts/browser_check.cjs",
                              str(root/"week-12/dashboard/index.html"),str(temp)],
                             root,timeout=240,
                             replacements=((str(temp),"<TEMP>"),(str(root),"<REPO>"),
                                           (str(Path.home()),"<HOME>")))
        write_text(reports/"m7_browser_test_results.txt",text)
        require(code == 0,"Fresh browser QA failed; inspect m7_browser_test_results.txt")
        status = read_json(temp/"week12_browser_checks.json")
        reference = read_json(reports/"week12_browser_checks.json")
        require(status == reference and status["status"]=="PASS"
                and status["filter_combinations_checked"]==60 and status["console_errors"]==0,
                "Fresh browser QA differs from M5 status")
        # Artifacts originate from the just-tested aggregate-only page.
        for kind in ("desktop","mobile"):
            content = (temp/f"dashboard_{kind}.png").read_bytes()
            require(content.startswith(b"\x89PNG\r\n\x1a\n"),"Invalid browser screenshot")
            (reports/f"m7_dashboard_{kind}.png").write_bytes(content)
        status = {**status, "screenshots":["m7_dashboard_desktop.png","m7_dashboard_mobile.png"],
                  "same_checks_as_m5":True}
        save_json(reports/"m7_browser_checks.json",status)
    return status
