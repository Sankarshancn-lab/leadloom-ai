# Week 5 — Feature importance — plan and draft

## Methodology
Which available lead characteristics best distinguish converted leads? Document encoded log-odds coefficients and odds ratios (categorical reference level or one training SD for numeric features), plus ten-repeat validation permutation importance measured as ROC-AUC drop. Profile the 5,000 new leads for blanks, duplicate IDs, category coverage and training-IQR flags. No deletion, clipping or imputation was justified. IQR flags are retained and not necessarily errors.

## Evidence and business implications
Highest observed validation permutation importance: rfq_count (mean AUC drop 0.1762). This is evidence of predictive contribution, not a causal effect. A small or negative permutation result indicates little measurable incremental contribution in this validation sample, not proof of no business value. Coefficient directions depend on coding, scaling and other predictors. Checklist for next week: six inputs ranked; coefficient mappings and odds ratios verified; permutation reproducible; two raw-source headlines reconciled; scoring-file quality and assumptions documented.

Evidence: reports/feature_importance.json, notebook, test log. Confirm local execution before submission.
