# Week 07 — CRM CSV export

Run the combined workflow from the project root using Python 3.11.9 and the
existing frozen Week 4 model. No additional packages or retraining required.

    python week-07\scripts\run_weeks_07_09.py

The output is artifacts/crm_lead_scores.csv, containing 5,000 unique IDs,
the original input fields, conversion_probability, lead_score (0–100),
priority and deterministic rank. The private CRM file is included in the
local Week 7 submission ZIP but never in the support package or Git.
Keep artifacts/ and submissions/*.zip ignored.

The official threshold is 60. Medium (40 to <60) is a proposed operational
choice; Low is <40. No predictions are labeled actual outcomes. Refer to
reports/crm_export_evidence.json and reports/week_07_evidence.html for
acceptance evidence, and notebooks/week_07_analysis.ipynb for commentary.
