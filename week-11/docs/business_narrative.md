# LeadLoom AI — Consolidated business narrative

**Client context:** IndiaMART B2B marketplace. **Data:** synthetic training datasets;
not actual IndiaMART operational records or outcomes.

## Situation and model evidence

Sales teams need a consistent method to prioritize enquiries without confusing
estimated conversion probability with confirmed sales. The historical batch
contains 12,000 labelled records and 4,773 conversions
(39.77%). The frozen L2 logistic regression uses a
chronological train/validation/test split of 7,960 /
2,022 / 2,018.
Preprocessing was fitted on training data only.

| Held-out criterion or measure | Result |
|---|---:|
| Test ROC-AUC (required ≥0.72) | 0.797205 |
| Test FPR at score ≥60 (required <25%) | 8.8525% |
| Margin below FPR limit | 16.15 pp |
| Precision | 76.32% |
| Recall | 43.61% |
| Specificity | 91.15% |
| True negatives / false positives | 1,112 / 108 |
| False negatives / true positives | 450 / 348 |

Both numerical acceptance criteria are met. At the prescribed cutoff,
450 of 798 actual conversions are missed. FPR and recall
have different denominators; low FPR does not guarantee high recall.

## Which features contribute to ranking?

Validation-only permutation importance (mean and SD of ROC-AUC drop):

| Feature | Mean AUC drop | SD | Repeats |
|---|---:|---:|---:|
| rfq_count | +0.17623 | 0.00886 | 10 |
| response_time_hours | +0.05349 | 0.00502 | 10 |
| enquiry_type | +0.04608 | 0.00478 | 10 |
| website_visits | +0.02559 | 0.00309 | 10 |
| company_size | +0.01866 | 0.00319 | 10 |
| industry | -0.00014 | 0.00059 | 10 |

The strongest measured contribution is rfq_count; these are predictive
associations, not causal effects. Negative or small importance does not prove
a feature has no business value. The original encoded coefficients, reference
levels, standardized units and odds ratios are documented in Week 5.

## New-lead operational queue (predicted, not observed)

All 5,000 distinct new leads have been reconciled to the frozen model.
High: **1,111 (22.22%)**;
medium: 1,034 (20.68%);
low: 2,855 (57.10%).
The score-40 boundary is proposed, while score 60 is required by the brief.

| Industry | New leads | Mean score | High priority | High share |
|---|---:|---:|---:|---:|
| Agriculture | 509 | 38.61 | 97 | 19.06% |
| Construction | 975 | 41.05 | 218 | 22.36% |
| Healthcare | 510 | 43.14 | 138 | 27.06% |
| Manufacturing | 1,972 | 40.90 | 428 | 21.70% |
| Retail | 1,034 | 40.36 | 230 | 22.24% |

New leads have no conversion labels. FPR, AUC, accuracy, precision and recall
are not calculated for this batch. No predicted score is a confirmed sale.

## Three prioritized business actions

1. **Pilot the high-priority queue within actual seller capacity.** Measure labelled outcomes
   and time-to-response before attributing value to the model.
2. **Retain a nurture and re-scoring pathway below score 60.** Low FPR comes with
   missed conversions; test policy effectiveness without adjusting the held-out threshold.
3. **Confirm event-time feature availability and monitor model behavior.** Check that RFQ count,
   website visits and response time are known at the exact decision point; use labelled pilot
   cohorts to monitor FPR, recall, calibration and drift.

Potential benefits are hypotheses; no revenue uplift, ROI or conversion improvement
has been measured. Synthetic data cannot establish live deployment validity.
Human peer and mentor review remain separate from technical verification.
