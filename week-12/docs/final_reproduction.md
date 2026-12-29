# LeadLoom AI — final reproduction and delivery instructions

## Review the handoff

Extract the aggregate-only Week 12 ZIP into a separate folder. Open `week-12/START_HERE.html` in Edge or Chrome. The dashboard is self-contained and works offline; the two-page brief, nine-slide presentation, executed notebook, criteria table and QA evidence are linked from the cover. The notebook's retained output can be read without the source datasets. Executing it requires the original repository and its local inputs.

## Reproduce in the original project

Use Windows CMD in the original LeadLoom AI repository and existing Python 3.11 virtual environment. Retain the source CSVs, SQLite database, frozen model, CRM export, prior weekly evidence and prior submission archives in their original local paths. The review ZIP is not a stand-alone training repository and intentionally omits private row-level data and the model/database binaries. Do not retrain the model or tune the score-60 cutoff on test data.

```cmd
cd /d "C:\path\to\leadloom-ai"
.venv\Scripts\activate.bat
python -m pip check
python -m pytest --version
node --version
python week-12\scripts\run_week12_m7.py
type week-12\reports\week12_m7_status.json
start "" "week-12\START_HERE.html"
```

If pytest is absent, install it in the active environment first (the previous regression verification used pytest 9.2.0). Use the project's existing requirements and package versions; M7 records the observed Python, Node and key Python dependency versions. Edge or Chrome and Node are required for the real-browser checks. M7 uses a temporary local isolated snapshot for all 12 Python suites and a temporary browser profile for QA. It executes a fresh consolidated notebook in a temporary output folder, reconstructs the original final dashboard, and verifies original evidence hashes before and after. It does not rerun M5/M6 writers or replace the verified dashboard, notebook or prior weekly artifacts.

## Deliverables and privacy

- Week 10 and Week 11 archives remain unchanged.
- Week 12 aggregate-only archive: `submissions/LeadLoom_AI_Week_12.zip`. Verify the status, exact archive size below 10 MB, manifest, and cover links. No raw datasets, row-level CRM records, model/database binaries or virtual environment are included.
- The full 5,000-row scored CRM CSV exists locally at `artifacts/crm_lead_scores.csv`. Its hash, unique IDs and reconciliation to the frozen model are verified. No row-level records are exposed in public dashboard data or the aggregate review archive.
- Only after explicitly confirming that the private recipient/channel is authorized for the full CRM CSV, use the optional local-only command below. It creates a separate archive outside the Git repository and never uploads it. Do not commit or publicly host the authorized-only file.

```cmd
python week-12\scripts\run_week12_m7.py --authorized-crm
```

## Outstanding external actions

Personally review and personalize the reflection draft; if edited, the original M6 hash no longer applies and the revised artifact must be reviewed and rehashed before repackaging. Open the presentation in PowerPoint and review the notes. Obtain genuine peer and mentor feedback, record actual changes, rehearse and deliver the presentation, and upload through the approved portal. If public dashboard publishing is explicitly required, publish only the aggregate-only dashboard after review. Monitor real operational feature timing/outcomes before any live pilot; results here concern synthetic data only. No external review, deployment, sales uplift or portal upload is claimed by these scripts.
