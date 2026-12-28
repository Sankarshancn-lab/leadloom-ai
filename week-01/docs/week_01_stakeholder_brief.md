# Week 1 — Stakeholder brief and data inventory
**Project:** IndiaMART B2B (proposed product name: LeadLoom AI)  
**Intern:** Sankarshan C N | Cynaris Solutions Pvt. Ltd.  
**Milestone:** Foundation & Discovery

## Task 1 — Restated stakeholder brief

The simulated stakeholder is the sales team of a mature B2B marketplace. The
team needs to decide which enquiries deserve follow-up when it cannot give
every lead equal attention. Using 12 months of labeled lead history, the
project will estimate the probability of a lead eventually converting via
logistic regression and express that probability as a lead quality score from
0 to 100. An export for 5,000 previously unscored leads will allow the sales
team to prioritize follow-up in a CRM. A business-oriented Jupyter notebook
will explain the model, evidence, and limitations. The goal is not to
guarantee conversion or replace salesperson judgment, but to support
consistent, evidence-based prioritization.

### Five analytical questions

1. What is the overall historical conversion rate, and how does it vary by
   industry, company size and enquiry type?
2. How are response time, RFQ count and website visits associated with
   conversion, after accounting for other available features?
3. Which features are associated with stronger or weaker conversion odds in
   a fitted logistic regression model?
4. Does the model discriminate converted from nonconverted leads on a held-out
   test set (ROC-AUC at least 0.72), and is its false-positive rate below 25%
   at score 60?
5. How many of the 5,000 new leads receive scores at or above 60, and how can
   the sales team prioritize them using a CRM-ready export?

The stakeholder was simulated using the supplied brief, not interviewed in
person. Sales capacity, CRM field conventions, and the prediction-time
definition of engagement features still need confirmation if available.

## Task 2 — Data inventory and reliability

| Source | Rows | Columns | Missing cells | Duplicate rows | Duplicate primary IDs | Intended use |
|---|---:|---:|---:|---:|---:|---|
| p207_leads.csv | 12,000 | 9 | 0 | 0 | 0 | Historical supervised training and evaluation |
| p207_new_leads_to_score.csv | 5,000 | 7 | 0 | 0 | 0 | Unlabeled CRM batch scoring |
| da_b2b_orders.csv | 600 | 13 | 0 | 0 | 0 | Supplementary only; order analytics if independently requested |
| da_customer_profiles.csv | 200 | 10 | 0 | 0 | 0 | Supplementary only; customer analytics if independently requested |
| da_product_catalogue.csv | 50 | 7 | 0 | 0 | 0 | Supplementary only; product analytics if independently requested |
| p207_data_dictionary.md | N/A | N/A | N/A | N/A | N/A | Definitions, project scope and provenance |

The two P207 CSVs are authoritative for this brief. No documented lead-level
join key connects them with the three DA files; avoid joining them or using
their post-outcome variables as predictive features. The three DA files'
provenance is not established by the P207 dictionary. Their complete source
column inventory and hashes are in reports/data_inventory.json.

### P207 source schema

| Field | Historical | New | Intended model role |
|---|---|---|---|
| lead_id | Yes | Yes | Unique identifier / CRM linkage; not predictive |
| created_date | Yes | No | Date-based split and trend analysis; not predictive |
| industry | Yes | Yes | Categorical feature |
| company_size | Yes | Yes | Categorical feature |
| enquiry_type | Yes | Yes | Categorical feature |
| response_time_hours | Yes | Yes | Numeric feature, subject to prediction-time check |
| rfq_count | Yes | Yes | Integer count (dictionary calls it text) |
| website_visits | Yes | Yes | Integer count, subject to prediction-time check |
| converted | Yes | No | Binary target, not a feature |

### Completeness and reliability conclusions

- Historical dates: 1 Dec 2025 through 30 Nov 2026 (365 distinct dates, 12 months).
- 4,773 converted leads, 7,227 nonconverted leads; overall conversion 39.775%.
- All five CSVs were inspected; no blank cells, duplicate full rows or duplicate
  primary identifiers were found. The two lead populations have no overlapping IDs.
- The same six candidate predictors exist in both P207 sources; all new
  categorical levels appeared in historical data.
- Historical predictors contain 185 repeated feature vectors beyond the first
  occurrence, despite distinct lead IDs. These are not automatically duplicates;
  investigate sensitivity to repeated patterns. Preserve valid leads.
- Dictionary explicitly identifies P207 data as synthetic, seeded, fictional.
  Results demonstrate an analytical workflow, not validated real-world performance.
- Missing cells alone do not establish accuracy. Check types, ranges,
  outliers, label semantics and prediction-time availability next week.
- Response time, RFQ count and visits are usable only if measured before the
  scoring decision. Their presence in the scoring file does not prove that
  availability in a real CRM. Document this assumption and test sensitivity.

## Task 3 — Five official acceptance criteria mapped to weeks

Only Week 1 and the broad workflow are currently visible; this is a proposed
schedule, to be reconciled with subsequent portal tasks.

| Official acceptance criterion | Proposed target week(s) | Evidence / validation |
|---|---|---|
| Test ROC-AUC >= 0.72 | Weeks 6–8; final check 12 | Held-out test probabilities and ROC-AUC |
| Feature importance documented | Weeks 7–8; review 10 | Encoded coefficient directions, scaled numeric effects, reference/encoding explanation; not causal |
| CRM CSV export for 5,000 new leads | Weeks 8–9; final check 12 | 5,000 unique preserved IDs, score 0–100, verified file |
| Jupyter notebook with business narrative | Weeks 2–5, 10–11; final check 12 | Executed notebook with context, plots, methods, results and recommendations |
| False-positive rate < 25% at score threshold 60 | Weeks 6–8; final check 12 | Score >=60 as positive, FPR = FP/(FP+TN), strictly below 0.25 |

### Proposed 12-week sequence (subject to full portal workflow)

| Week | Planned outcome |
|---:|---|
| 1 | Stakeholder brief, analytical questions, inventory and acceptance map |
| 2 | Data exploration and brief analysis |
| 3 | Reproducible data pipeline and baseline metrics |
| 4 | Core analysis and visualizations |
| 5 | Core analysis and visualizations, segment-level patterns |
| 6 | Deep-dive analysis and logistic regression development |
| 7 | Model evaluation and threshold analysis |
| 8 | Feature importance, scoring pipeline and validated export |
| 9 | Dashboard v1, CRM review and feedback |
| 10 | Final report and recommendations |
| 11 | Final report, notebook and recommendations |
| 12 | Final quality gates and submission |

### Evaluation guardrails

Candidate chronological split: train December–July (7,960 rows), validation
August–September (2,022 rows), final test October–November (2,018 rows).
Confirm during modeling; keep final test outcomes separate from feature/model
selection. Fit all preprocessing on training only. Report discrimination,
confusion matrix, calibration and segment performance; compare a dummy
baseline. Scores are 100 times estimated conversion probabilities, not
guarantees. Do not tune the official threshold of 60 on the final holdout.

## Week 1 status

All three requested evidence documents are prepared. This milestone does not
claim that the final model, acceptance criteria, dashboard, notebook or CRM
export have been completed. Validation consists of inventory evidence checks;
final modeling and portal submission remain pending.
