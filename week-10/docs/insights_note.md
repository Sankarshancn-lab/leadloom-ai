# Week 10 — Insights note

**Project:** LeadLoom AI | IndiaMART B2B client context  
**Scope:** synthetic project datasets; not actual IndiaMART operational performance.

## Acceptance result

The fixed model achieved a held-out false-positive rate of **8.8525%**
at score ≥60, against the strict requirement of less than 25%.
The margin is **16.15 percentage points**.
There were 108 false positives among 1,220 actual
non-converters (108 / (108 + 1,112)).
The validation FPR at the same cutoff was 6.6285%; no threshold
or model selection was performed using the test data.

## Historical decision trade-off

| Measure | Held-out result |
|---|---:|
| Records | 2,018 |
| ROC-AUC | 0.797205 |
| True negatives / false positives | 1,112 / 108 |
| False negatives / true positives | 450 / 348 |
| Precision | 76.32% |
| Recall | 43.61% |
| Specificity | 91.15% |
| False-negative rate | 56.39% |

The fixed cutoff identifies 348 of 798 actual historical
conversions but misses 450. A low false-positive rate does not mean most
actual conversions are captured. Keep a follow-up pathway for leads below 60.

## Operational scoring (predictions only)

The 5,000 unlabelled new leads contain 1,111 high-priority
(22.22%), 1,034 medium-priority
(20.68%), and 2,855 low-priority
(57.10%). The scores describe predicted prioritization;
these leads have no observed outcomes. Do not calculate FPR or other
classification-quality measures on this cohort.

## Recommended next steps

1. Pilot the high-priority queue within seller capacity and record real conversion outcomes.
2. Nurture and periodically re-score lower-scoring leads; do not discard them automatically.
3. Confirm timing and availability of engagement features before deployment; track FPR, recall and calibration when labels arrive.

Benefits are hypotheses, not measured revenue or conversion uplift.
The source CSVs, verified model and CRM export remain unchanged. M1 reconciled
the protected inputs, chronological cohorts, existing metrics and export.
See the executed notebook and standalone report for reproducible evidence.
