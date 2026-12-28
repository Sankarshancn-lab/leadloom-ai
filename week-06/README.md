# LeadLoom AI — Week 06: Deep-dive analysis and feature importance validation

Reuses the frozen Week 4 model and Week 5 explanation. Independently
reconciles two RFQ training-period headlines from the original CSV against
SQLite; checks manual logit reconstruction, exact coefficient agreement and
validation permutation reproducibility; reports validation industry metrics
and a sensitivity model using only static features.

The sensitivity model is evaluated on validation only and does not replace
the original model. Confirm that response time, RFQ count and website visits
are available before scoring; synthetic data is not evidence of real-world
generalization. No final test selection, retraining or threshold tuning is performed.

## Deliverables
- reports/deep_dive.json
- reports/acceptance_checklist.csv (met/not met and exact named checks)
- reports/validation_industry_segments.csv
- Notebook, offline HTML evidence report, insights note, tests.

## Run
Recommended: the combined workflow. Isolated rerun after Weeks 4 and 5:

    python week-06\scripts\run_week06.py
    python week-04\scripts\build_evidence.py --week 6
    cd week-06
    python -m unittest discover -s tests -v

Final CRM export and later portal milestones are not included here.
