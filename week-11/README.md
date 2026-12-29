# Week 11 — Integration and criteria review

M3 independently verifies all five project criteria from actual existing
datasets and the frozen model. The original artifacts and Week 1–10 evidence
are checked before and after execution. Feature importance is recalculated
only on the original validation cohort. Historical classification quality
uses labelled historical test data only; new leads are unlabelled.

Run in the original Windows repository and virtual environment:

```cmd
python -m unittest discover -s week-11\tests -v
python week-11\scripts\run_week11_m3.py
```

Full regression suites run in an isolated temporary project snapshot with the
active Python interpreter, to avoid altering original files.

Evidence under `reports/` includes:

- `week11_m3_status.json`: verified integration status.
- `criteria_to_evidence.csv` and JSON: five official criteria.
- `integration_evidence.json`: reconciled aggregate results.
- `artifact_manifest.json`: paths, SHA-256, sizes, local-only restrictions.
- `regression_results.json` and `regression_test_results.txt`: actual test results.

Earlier notebooks are validated structurally; this is not evidence that they
ran in real kernels. Week 10's genuine kernel execution is independently
checked against its status and submitted archive. A consolidated, genuinely
executed project narrative notebook and external review preparation are M4.
Actual peer and mentor comments and portal submission must be recorded
separately, never invented.

The data dictionary identifies the datasets as synthetic. The documented
`rfq_count` field is text, but the existing verified pipeline treats it
as a nonnegative integer. No row-level data, model artifacts or identifiers
are emitted in aggregate integration results.
