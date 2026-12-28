# LeadLoom AI — Week 03: Data pipeline + baseline metrics

Cynaris Solutions | IndiaMART B2B | Sankarshan C N

## Workflow

The authoritative P207 historical and new-lead files are validated and loaded
into a typed local SQLite database. Python handles CSV parsing and fail-fast
integrity checks; SQL computes the baseline business metrics. The pipeline
writes a temporary database before replacing the generated local database
on success. It does not modify raw source files or earlier week folders.
The three supplementary DA files remain separately inventoried from Weeks 1–2;
no documented lead join key has been provided.

Training (before 1 Aug 2026) = 7,960; validation (Aug–Sep) = 2,022;
final test (Oct–Nov) = 2,018. Final test labels are not used for model
selection. The total historical label breakdown is descriptive and was
already reported in Week 1; the database holds all raw historical labels.
Restrict outcome-linked analyses to the training/validation views as appropriate.

## Run locally (Windows CMD)

Extract the ZIP into the existing independent C:\Users\Asus\leadloom-ai
directory (adds only week-03). No new packages are required.

    cd /d C:\Users\Asus\leadloom-ai
    .venv\Scripts\activate.bat
    cd week-03
    python scripts\run_week03.py
    python -m unittest discover -s tests -v
    python -m pip check

Default database: data\processed\leadloom.sqlite (at project root).
Outputs: reports\pipeline_manifest.json, baseline_metrics.json, and CSVs.
The generated database is intentionally excluded from this submission archive.

## Establish version control

After successful local validation:

    python scripts\setup_version_control.py

This verifies the project root, refuses to operate inside an enclosing
repository, initializes an independent local Git repository if necessary,
appends missing ignore rules, and checks that raw data, generated database
and .venv are excluded. It never stages, commits, changes remotes or pushes.

Review the working tree, then stage the intended scope only:

    cd /d C:\Users\Asus\leadloom-ai
    git status --short
    git add -- .gitignore week-01 week-02 week-03
    git diff --cached --stat
    git diff --cached --name-only

Review the exact file list before committing. If satisfactory:

    git commit -m "feat: establish lead scoring pipeline and baseline metrics"
    git status --short
    git log -1 --oneline

Do not push or create a remote until confirmed. If Git rejects author identity,
configure the project-local identity only after selecting the correct details.

## Submission

See docs/week_03_report.md, SQL scripts and reproducible evidence. Tests were
run on the available Python 3.12 environment; Windows and local Git commit
must be verified separately. No final logistic regression acceptance is claimed.
