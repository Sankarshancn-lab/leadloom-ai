# LeadLoom AI — project reflection
Draft for Sankarshan C N to review and personalize before submission.

## What worked

I used Python and SQLite to reconcile the synthetic historical and new-lead data, establish chronological disjoint cohorts, and retain source/model hashes. The frozen logistic regression pipeline exceeded the test ROC-AUC target (0.797205 vs 0.72) and the fixed false-positive-rate acceptance condition (8.852459% vs <25% at score 60). The independent checks, 5,000 reconciled CRM records, feature importance analysis and consolidated notebook made the results traceable. The final dashboard separates observed outcomes from new predictions, and automated Edge browser checks passed 60 filter combinations without console errors.

## What I would change

The threshold has an explicit trade-off: only 348 of 798 actual conversions were captured on the held-out test set, with 450 below 60. I would maintain a nurture and re-scoring pathway rather than treat lower scores as rejections. Before using the model operationally, I would confirm that RFQ count, website visits and response time are actually known at the scoring moment. I would also declare the regression test runner as a development dependency and check it before running the full suites; the initially missing pytest package was resolved and all 77 M3 tests subsequently passed.

## Skills I developed

- Python: schema and input validation, reconciliation, reproducible reports, SHA-256 provenance checks, unittest/pytest and structured evidence.
- SQL/SQLite: cohort extraction, chronological split integrity and aggregate business metrics.
- Scikit-learn and logistic regression: train-only preprocessing, probability scoring, fixed threshold evaluation, ROC-AUC, confusion-matrix denominators and validation permutation importance.
- Communication: explain precision/recall/FPR trade-offs, build an interactive aggregate-only dashboard, distinguish historical labels from unlabelled predictions and express expected business impact as a hypothesis.

## Next steps

Request genuine mentor and peer feedback, rehearse and deliver the presentation, and record observed review comments. Confirm scoring-time feature availability, collect outcome labels and test a capacity-aware pilot before suggesting live deployment or commercial uplift. Upload the verified deliverables through the portal once ready. This work does not claim a completed review, live deployment or real IndiaMART sales results.
