"""Create and genuinely execute the consolidated project notebook."""

import json
import os
import sys
import tempfile
from pathlib import Path


def execute_consolidated(root: Path, destination: Path) -> dict:
    import nbformat
    from nbclient import NotebookClient

    md, code = nbformat.v4.new_markdown_cell, nbformat.v4.new_code_cell
    nb = nbformat.v4.new_notebook(cells=[
        md("""# LeadLoom AI — IndiaMART B2B integration review

Consolidated reproducible evidence for all five official acceptance criteria.
Data are synthetic. Historical outcomes and predicted new-lead rankings are
separate. This notebook verifies the frozen model and the existing project;
no model fitting or test-set threshold tuning is performed."""),
        code("""import os
import sys
from pathlib import Path

cwd = Path.cwd().resolve()
root = next((p for p in (cwd, *cwd.parents)
             if (p / "week-11/reports/week11_m3_status.json").is_file()), None)
if root is None:
    raise RuntimeError("Execute inside the existing LeadLoom AI repository")
for week in (4, 5, 7, 8, 9, 10, 11):
    sys.path.insert(0, str(root / f"week-{week:02d}/src"))
expected_python = os.environ.get("LEADLOOM_NOTEBOOK_PYTHON")
if expected_python:
    assert Path(sys.executable).resolve() == Path(expected_python).resolve()
from IPython.display import HTML, Markdown, display
from leadloom_integration.review import require_m3, narrative_markdown
from leadloom_integration.aggregates import compare
from leadloom_integration.verification import (
    verify_frozen_model, verify_importance, verify_narrative, verify_dashboard,
)
from leadloom_fpr.reporting import render_visuals
evidence, criteria, status = require_m3(root)
print("Python:", sys.version.split()[0])
print("M3 protected evidence and all five criteria validated.")"""),
        md("## 1. Frozen model, data integrity and CRM export"),
        code("""frozen = verify_frozen_model(root)
compare(frozen, evidence["frozen_model"], "Fresh frozen model")
t = frozen["historical_test"]
new = frozen["new_leads_predicted_only"]
print("Cohort counts:", frozen["cohort_counts"])
print(f"Test AUC: {t['roc_auc']:.9f}; FPR at inclusive score 60: {t['fpr']:.6%}")
print(f"Confusion matrix TN={t['tn']}, FP={t['fp']}, FN={t['fn']}, TP={t['tp']}")
assert t["roc_auc"] >= 0.72 and t["fpr"] < 0.25 and t["score_threshold"] == 60
assert new["records"] == new["unique_ids"] == 5000
assert new["classification_metrics_applicable"] is False
print("CRM export: 5,000 distinct leads; scoring and ranks reconciled to frozen pipeline.")
print("No classification-quality metric calculated on unlabelled new leads.")"""),
        md("## 2. Feature importance and document integrity (validation only)"),
        code("""importance = verify_importance(root, frozen)
compare(importance, evidence["feature_importance"], "Fresh importance")
print(f"Verified {importance['coefficient_count']} encoded coefficients and "
      f"{importance['permutation_features']} permutation-importance rows.")
for row in importance["permutation_importance"]:
    print(f"{row['feature']}: mean AUC drop {row['mean_auc_drop']:+.6f} "
          f"(SD {row['std_auc_drop']:.6f}, {row['repeats']} repeats)")
print("Contributions are associative, not causal.")"""),
        md("## 3. Business narrative and independent dashboard reconciliation"),
        code("""narrative, identifiers = verify_narrative(root, frozen, importance)
compare(narrative, evidence["business_narrative"], "Fresh narrative")
dashboard = verify_dashboard(root, narrative, identifiers)
compare(dashboard, evidence["dashboard"], "Fresh dashboard render")
print("All industry, company-size, enquiry-type, priority and score-bin aggregates reconciled.")
print(f"Dashboard render: {dashboard['industry_filter_options']} industry options, aggregate only.")
print("Actual manual browser interactions and human reviews remain unverified.")"""),
        md("## 4. Decision evidence and visual trade-offs"),
        code("display(HTML(render_visuals(frozen)))"),
        md("## 5. Client-focused narrative, recommendations and limitations"),
        code("display(Markdown(narrative_markdown(evidence)))"),
        md("## 6. Official acceptance and handoff"),
        code("""for row in criteria:
    print(f"{row['criterion']}: {row['status']} — {row['result']}")
assert all(row["status"] == "MET" for row in criteria)
print("Technical criteria: 5/5")
print("Actual peer and mentor review, portal upload, and live feature timing verification remain outstanding.")"""),
        md("""### Reproduction

Run this notebook in the original repository and Python environment. The
raw source files, frozen model and CRM export stay local. No row-level
records are emitted. Refer to the Week 11 criteria table, review brief,
gap register, actual test logs, and reviewer forms. No commercial uplift,
production deployment or stakeholder approval is asserted."""),
    ])
    metadata = {"name": "python3", "display_name": "Python 3 (LeadLoom AI environment)", "language": "python"}
    nb.metadata.kernelspec = metadata
    nb.metadata.language_info = {"name": "python", "version": sys.version.split()[0]}

    # Use the same controlled temporary-kernel approach proven by Week 10.
    with tempfile.TemporaryDirectory(prefix="leadloom-integration-kernel-") as temp:
        folder = Path(temp)
        kernel = folder / "kernels" / "leadloom-week11-local"
        kernel.mkdir(parents=True)
        (kernel / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "LeadLoom Week 11 temporary kernel", "language": "python",
        }), encoding="utf-8")
        keys = ("JUPYTER_PATH", "LEADLOOM_NOTEBOOK_PYTHON")
        old = {key: os.environ.get(key) for key in keys}
        try:
            os.environ["JUPYTER_PATH"] = str(folder) + (os.pathsep + old["JUPYTER_PATH"] if old["JUPYTER_PATH"] else "")
            os.environ["LEADLOOM_NOTEBOOK_PYTHON"] = sys.executable
            client = NotebookClient(nb, timeout=300, kernel_name="leadloom-week11-local",
                                    allow_errors=False, resources={"metadata": {"path": str(root)}})
            executed = client.execute(cwd=str(root))
        finally:
            for key, value in old.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
    executed.metadata.kernelspec = metadata
    analysis = [c for c in executed.cells if c.cell_type == "code"]
    errors = sum(o.get("output_type") == "error" for cell in analysis for o in cell.outputs)
    if not analysis or errors or any(not isinstance(c.execution_count, int) or c.execution_count < 1 for c in analysis):
        raise ValueError("Consolidated notebook real-kernel execution failed")
    nbformat.validate(executed)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_file = destination.with_suffix(".tmp")
    nbformat.write(executed, temp_file)
    temp_file.replace(destination)
    nbformat.validate(nbformat.read(destination, as_version=4))
    return {"executed": True, "code_cells": len(analysis), "error_outputs": errors,
            "python_version": sys.version.split()[0]}
