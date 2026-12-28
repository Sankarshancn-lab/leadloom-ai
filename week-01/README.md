# LeadLoom AI — Week 01
IndiaMART B2B lead scoring | Cynaris Solutions | Sankarshan C N

## Week 1 deliverables
- docs/week_01_stakeholder_brief.md: restated brief, analytical questions, data inventory, reliability and acceptance mapping.
- reports/data_inventory.json: reproducible dataset inventory, hashes and source checks.
- scripts/audit_data.py, tests/test_audit.py: standard-library audit and evidence validation.
- reports/test_results.txt: recorded validation results.

## Windows CMD (standalone project)
Keep this independent from all previous projects. Extract this ZIP under a new
C:\Users\Asus\leadloom-ai directory, as the week-01 subfolder.
Copy the five original CSVs and p207_data_dictionary.md to
C:\Users\Asus\leadloom-ai\data\raw (not inside the submission archive).

Run from CMD:

    cd /d C:\Users\Asus\leadloom-ai
    py -3.11 -m venv .venv
    .venv\Scripts\activate.bat
    cd week-01
    python scripts\audit_data.py --data-dir ..\data\raw
    python -m unittest discover -s tests -v

No third-party installation is required for Week 1. Python 3.11 is the intended
Windows version; evidence was generated and verified on the available Python 3.12
workspace, not on the user's laptop. Keep raw files outside version control.
The ZIP intentionally excludes datasets, virtual environments, and model artifacts.

Submission: upload this archive to Week 1 after reviewing the brief and confirming
local validation. No official portal submission or Git commit has been performed.
