# LeadLoom AI — Week 04: Model AUC ≥0.72 on test set

Cynaris Solutions | IndiaMART B2B | Sankarshan C N

## Workflow and evidence

Uses the existing Week 3 SQLite database and source manifest. Reconciles all
17,000 lead records back to both original CSVs. Uses six input features,
training-only preprocessing, fixed logistic regression, disjoint chronological
splits and no test-set tuning. Test AUC and confusion matrix are saved in
reports/model_metrics.json, and the ROC curve in reports/roc_curve.csv.
The notebook and HTML report explain methods, results and the business impact.
The 5,000 new leads have no outcomes; they are not used to evaluate AUC.

## Windows CMD — all three weeks

Extract the combined distribution into C:\Users\Asus\leadloom-ai.
Use the existing Python 3.11 virtual environment and Week 3 database.

    cd /d C:\Users\Asus\leadloom-ai
    .venv\Scripts\activate.bat
    python -m pip install -r week-04\requirements.txt
    python week-04\scripts\run_weeks_04_06.py

This runs Weeks 4–6 sequentially, stopping if any command or acceptance check
fails, writes a separate submission ZIP per successful week once all three
pass, and does not stage, commit or push Git changes. No Jupyter install is
required to generate the notebooks; the authored Python evidence cell is
executed directly by the evidence builder. To explore them interactively,
open with a compatible Jupyter notebook editor later.

The saved model is generated locally in artifacts/leadloom_logistic.joblib, so
it is not included in the distribution or submission archives. Only load the
trusted artifact from your own successful execution. Pin versions as specified;
do not substitute other package versions without reviewing reproducibility.

## Scope
Week 4 evidence covers the AUC criterion, source reconciliation, self-review
and the "so what". The threshold-60 FPR is also reported for the existing
official criterion. The CRM export and remaining milestones are not completed.
