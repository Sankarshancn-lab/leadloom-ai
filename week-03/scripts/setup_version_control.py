"""Initialize a dedicated project repository; never stage, commit, push or touch remotes."""

import argparse
import subprocess
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
RULES = (
    "/.venv/", "/data/raw/", "/data/processed/", "/artifacts/",
    "__pycache__/", "*.py[cod]", ".pytest_cache/", ".ruff_cache/",
    ".ipynb_checkpoints/", ".env", ".env.*", "*.sqlite", "*.sqlite3",
    "*.db", "*.zip", "*.log",
)


def git(root, *args, check=True):
    return subprocess.run(["git", "-C", str(root), *args], check=check,
                          capture_output=True, text=True)


def setup(root: Path) -> None:
    root = root.resolve()
    if root.name.lower() != "leadloom-ai":
        raise ValueError("Expected dedicated leadloom-ai folder")
    for week in ("week-01", "week-02", "week-03"):
        if not (root / week / "README.md").is_file():
            raise ValueError(f"Missing expected project milestone: {week}")
    git(root, "--version")
    probe = git(root, "rev-parse", "--show-toplevel", check=False)
    if probe.returncode == 0:
        if Path(probe.stdout.strip()).resolve() != root:
            raise ValueError("An enclosing Git repository was detected; refusing to initialize")
    elif (root / ".git").exists():
        raise ValueError("Existing Git metadata could not be verified")
    else:
        git(root, "init", "-b", "main")
    ignore = root / ".gitignore"
    if ignore.is_symlink():
        raise ValueError("Refusing to modify symlinked .gitignore")
    existing = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    lines = set(existing.splitlines())
    missing = [rule for rule in RULES if rule not in lines]
    if missing:
        with ignore.open("a", encoding="utf-8") as handle:
            handle.write(("\n" if existing and not existing.endswith("\n") else "") +
                         "# LeadLoom AI private data and generated artifacts\n" +
                         "\n".join(missing) + "\n")
    for path in ("data/raw/p207_leads.csv", "data/processed/leadloom.sqlite", ".venv/Scripts/python.exe"):
        if git(root, "check-ignore", "--", path, check=False).returncode != 0:
            raise ValueError(f"Git ignore check failed: {path}")
    tracked = git(root, "ls-files", "--", "data/raw", "data/processed", ".venv").stdout.strip()
    if tracked:
        raise ValueError("Private/generated paths are already tracked; review before proceeding")
    print("PASS: dedicated repository and ignore rules verified")
    print(git(root, "status", "--short").stdout or "Working tree clean")
    print("No files staged, committed or pushed by this script.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=DEFAULT_ROOT)
    setup(parser.parse_args().project_root)
