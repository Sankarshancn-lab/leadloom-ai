# Week 10 deliverables and reproduction

## Read first

- `insights_note.md`: short business insights and limitations.
- `../reports/week_10_evidence.html`: question-labelled charts and acceptance evidence.
- `../notebooks/week_10_analysis.ipynb`: genuinely executed notebook; rerun inside the original repository.
- `../reports/acceptance_checklist.csv`: criterion, result, status and evidence path.
- `../reports/frozen_model_validation.json`: reproducible aggregate M1 evidence.
- `../reports/test_results.txt`: actual automated test log.
- `../reports/submission_manifest.json`: file sizes and SHA-256 hashes.

## Reproduce in Windows CMD

Use the existing Python 3.11 virtual environment and original Week 1–9 project.
The original CSVs, SQLite database, frozen pipeline and CRM export are local
requirements; they are deliberately excluded from the submission archive.

```cmd
cd /d C:\Users\Asus\leadloom-ai
.venv\Scripts\activate.bat
python -m pip check
python -c "import nbformat, nbclient, ipykernel; print('Notebook dependencies: OK')"
python week-10\scripts\run_week10_m1.py
python week-10\scripts\run_week10_m2.py
```

M2 runs all Week 10 unit tests, creates the notebook through a real temporary
kernel bound to the active Python, validates the fresh results against M1,
generates an HTML report and short note, and packages the exact allowlisted files.
No new model is fitted. No original raw data, SQLite database or export is modified.
The notebook dependencies above must be installed in the existing environment;
no dependencies are installed automatically.

The M2 status JSON outside the ZIP records actual package size and SHA-256.
The ZIP is checked for contents, independent manifest hashes, CRC and strict
size below 10 MB. It does not include private row-level data or model binaries.

Portal upload and human review must be performed separately. The code does not
claim those actions happened. All results are derived from synthetic data.
