"""Execute existing weekly suites in a temporary isolated project snapshot."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_regression(root: Path) -> tuple[list[dict], str]:
    suites = []
    logs = []
    with tempfile.TemporaryDirectory(prefix="leadloom-regression-") as folder:
        snapshot = Path(folder)
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache", ".ruff_cache", ".venv")
        for name in ("data", "artifacts", "submissions", *(f"week-{n:02d}" for n in range(1, 12))):
            source = root / name
            if not source.is_dir():
                if name == "submissions":
                    continue
                raise ValueError(f"Regression snapshot required directory missing: {name}")
            shutil.copytree(source, snapshot / name, ignore=ignore)
        for name in (".gitignore", "pyproject.toml", "pytest.ini", "setup.cfg"):
            if (root / name).is_file():
                shutil.copy2(root / name, snapshot / name)

        for week in range(1, 12):
            name = f"week-{week:02d}"
            tests = snapshot / name / "tests"
            if not tests.is_dir():
                raise ValueError(f"Regression test directory missing: {name}")
            # Prefer current-week imports; also expose unique earlier packages.
            locations = [snapshot / f"week-{n:02d}" / location
                         for n in range(week, 0, -1)
                         for location in ("src", "", "scripts")]
            env = os.environ.copy()
            env["PYTHONPATH"] = os.pathsep.join(str(path) for path in locations if path.is_dir())
            command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"{name}/tests"]
            print(f"Running {name} regression suite in isolated snapshot...", flush=True)
            completed = subprocess.run(
                command, cwd=snapshot, env=env, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                encoding="utf-8", errors="replace", timeout=300, check=False,
            )
            output = completed.stdout
            matches = re.findall(r"\b(\d+) passed\b", output)
            passed = int(matches[-1]) if matches else 0
            status = "PASS" if completed.returncode == 0 and passed else "FAIL"
            suites.append({"week": name, "status": status, "passed_tests": passed,
                           "returncode": completed.returncode})
            logs.append(f"=== {name} | {status} ===\n{output}")
            print(f"{name}: {status} | {passed} passed", flush=True)
    return suites, "\n\n".join(logs)
