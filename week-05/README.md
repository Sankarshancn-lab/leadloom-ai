# LeadLoom AI — Week 05: Feature importance plan and draft

Depends on the fitted model and verified metrics from Week 4. The same
artifact is checked against its saved SHA-256 and Week 3 database identity.

## Deliverables
- New-lead data quality (5,000 rows, nulls, repeated IDs, category coverage,
  numeric ranges and training IQR flags): reports/feature_importance.json.
- Encoded logistic regression coefficients, reference categories, standard
  deviation units and odds ratios: reports/coefficients.csv.
- Original-feature permutation importance on validation: reports/permutation_importance.csv.
- Notebook, HTML evidence report and insights note with a concrete plan/checklist.

No data was deleted or imputed; the IQR flags are not confirmed errors.
Importance is predictive association, not causal; correlated predictors
may mask incremental relevance. No test-set analysis is used for explanations.

## Run
Recommended: run the combined workflow from the project root using
week-04/scripts/run_weeks_04_06.py. For the isolated Week 5 rerun after Week 4:

    python week-05\scripts\run_week05.py
    python week-04\scripts\build_evidence.py --week 5
    cd week-05
    python -m unittest discover -s tests -v

The original model is not retrained in Week 5.
