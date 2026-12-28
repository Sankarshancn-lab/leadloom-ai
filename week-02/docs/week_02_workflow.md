# Week 2 — Workflow and acceptance checklist

| Requirement from Week 2 milestone | Evidence |
|---|---|
| Review client project brief | EDA report section 1 |
| Check dimensions and data types | EDA report section 2; eda_profile.json and column_profile.csv |
| Check null counts | EDA report section 2, per-column and per-source |
| Explore key-column distributions | EDA report section 3; numeric_summary.csv, feature_distributions.csv and monthly_volume.csv |
| Document 3–5 initial observations and hypotheses | EDA report section 4: exactly five, with counts and rates |
| Structured report | Self-contained HTML report with tables, charts and methodology |
| Reproducibility and tests | CLI, source modules, unit/evidence test suite |

## Validation boundaries

Data profiling is observational. The code parses and validates the two
P207 lead data tables without cleaning or mutating them. It inventories
all five supplied CSVs, with project-specific distributions only for
P207. The three DA files are supplementary and not joined. The supplied
dictionary is hashed and consulted for synthetic provenance.

The target breakdown for all history is descriptive, already documented
in Week 1; associations involving the outcome use only the planned
training period. The 60-score threshold and final test set must remain
separate from feature/model selection. No final model acceptance criteria
are claimed passed.

Next: verify the local run, compare the visible portal task cards, submit
Week 2 when complete, then inspect Week 3 requirements.
