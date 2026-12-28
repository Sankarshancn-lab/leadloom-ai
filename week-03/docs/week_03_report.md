# Week 3 — Data pipeline and baseline metrics

## Client milestone
Build a repeatable data pipeline using Python and/or SQL, calculate
baseline metrics, and establish version control for analysis scripts.

## Implementation
1. Validate CSV schema, required values, unique lead IDs, binary labels,
   finite nonnegative numeric features and documented historical dates.
2. Load the original typed records into constrained SQLite tables.
3. Verify database integrity, row counts and disjoint chronological splits.
4. Calculate business metrics with SQL and export CSV and JSON evidence.
5. Learn a constant-probability no-skill baseline from training prevalence
   and evaluate only on the validation period.
6. Supply a guarded local Git setup and a reviewed staging/commit workflow.

## Verified business baseline (full historical cohort, descriptive)
| Metric | Result |
|---|---:|
| Total historical leads | 12,000 |
| Converted | 4,773 |
| Nonconverted | 7,227 |
| Conversion rate | 39.775% |
| Mean response time | 12.699 hours |
| Mean RFQ count | 1.599 |
| Mean website visits | 15.587 |
| New leads (unlabeled) | 5,000 |

No rows were dropped, imputed, or altered. Duplicate identities or malformed
inputs fail the run rather than being silently discarded. Real data may
require different cleaning decisions; P207 lead data is synthetic.

## Chronological evaluation design
| Split | Dates | Count |
|---|---|---:|
| Training | Dec 2025–Jul 2026 | 7,960 |
| Validation | Aug–Sep 2026 | 2,022 |
| Final test | Oct–Nov 2026 | 2,018 |

## No-skill baseline (validation only)

A constant score of 39.887 (100 × the 3,175/7,960 training prevalence)
gives every validation lead the same predicted probability.

| Metric | Result |
|---|---:|
| Validation ROC-AUC | 0.500 |
| Accuracy at score 60 | 60.44% |
| False-positive rate at score 60 | 0% |
| Recall at score 60 | 0% |
| Precision | Undefined (no predicted positives) |
| TN / FP / FN / TP | 1,222 / 0 / 800 / 0 |

A zero false-positive rate is not meaningful here in isolation: the
baseline identifies no converted leads. Logistic regression is required
later, and must meet both official acceptance criteria on held-out test
data without tuning on that set. Confirm prediction-time availability
of engagement features and avoid outcome leakage.

## Reliability and evidence
- Source hashes and row counts: pipeline_manifest.json
- Business KPIs and no-skill baseline: baseline_metrics.json and CSVs
- SQL scripts: schema.sql, baseline.sql, segment_baseline.sql
- Automated tests: test_results.txt
- Version control: safe setup script and README instructions; local Git
  repository setup and actual commit require confirmation on Windows.

The final CRM export, Jupyter notebook and logistic regression model are
not part of this week's completed scope.
