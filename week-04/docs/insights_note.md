# Week 4 — Model AUC ≥ 0.72 — refine, review and prove

## Methodology
Use 12 months of synthetic B2B lead data. Reconcile raw CSVs to the Week 3 SQLite database, fit one-hot encoding (reference category omitted) and standardization on 7,960 training leads, then fit a fixed L2 logistic regression (C=1). Validate on 2,022 later leads and evaluate the unchanged model on 2,018 final test leads. The unlabelled 5,000 new leads cannot measure AUC; they are checked for scoring compatibility. No test-set tuning.

## Evidence and business implications
Test ROC-AUC 0.7972 compares to the official threshold 0.72. At score 60, FPR is 8.85% and recall is 43.61%. AUC measures ranking, not percentage accuracy. A high threshold can reduce unproductive calls while missing potentially converting leads. Retain the fixed threshold for acceptance; do not treat predictive probabilities as guaranteed sales.

Evidence: reports/model_metrics.json, notebook, test log. Confirm local execution before submission.
