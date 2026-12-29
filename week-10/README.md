# Week 10 — fixed score 60 false-positive-rate validation

## M1: frozen-model validation

From the existing LeadLoom AI repository and its Python 3.11 environment:

```cmd
python -m unittest discover -s week-10\tests -v
python week-10\scripts\run_week10_m1.py
```

The runner validates data, model and database hashes against Week 4 evidence;
reconciles historical rows and disjoint chronological cohorts; loads the existing
trusted fitted pipeline; independently calculates held-out FPR; compares all
original test and validation metrics; and validates the existing CRM export
against re-inference. It does not fit or rewrite the model, change a threshold,
or write original data, database, or CRM export.

The official threshold is inclusive (probability >= 0.60; score >= 60).
FPR = FP / (FP + TN), computed only on the labelled historical test cohort.
The new-lead distribution represents predictions, not outcomes.
Evidence is aggregate-only: `reports/frozen_model_validation.json`.
A failure is reported explicitly and the runner exits nonzero.

This is M1 only. M2 reports, visuals, executed notebook, final packaging
and review are not claimed complete by this module.
