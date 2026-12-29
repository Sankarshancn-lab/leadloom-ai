"""Build and genuinely execute the Week 10 notebook with the active Python."""

import json
import os
import sys
import tempfile
from pathlib import Path


def execute_notebook(root: Path, destination: Path) -> dict:
    """Use a temporary kernelspec pointing to the active virtual environment."""
    try:
        import ipykernel  # noqa: F401
        import nbformat
        from nbclient import NotebookClient
    except ImportError as exc:
        raise RuntimeError(
            "Actual notebook execution needs nbformat, nbclient and ipykernel in the active .venv"
        ) from exc

    md = nbformat.v4.new_markdown_cell
    code = nbformat.v4.new_code_cell
    notebook = nbformat.v4.new_notebook(cells=[
        md("""# LeadLoom AI | Week 10 — False-positive rate at score 60

**Client context:** IndiaMART B2B • **Data:** synthetic internship datasets

The official requirement is a false-positive rate strictly below 25% at
the inclusive score threshold of 60. We use the original frozen logistic
regression model and labelled historical held-out cohort. The 5,000
unlabelled new leads are used only for operational prioritization, never
for calculating classification-quality metrics.

The source CSVs and stored model are required locally to rerun the notebook;
this notebook does not contain row-level client data."""),
        code("""import json
import os
import sys
from pathlib import Path

# Run from the project root or any directory within it.
cwd = Path.cwd().resolve()
root = next((p for p in (cwd, *cwd.parents)
             if (p / "week-04" / "reports" / "model_metrics.json").is_file()
             and (p / "week-10" / "src").is_dir()), None)
if root is None:
    raise RuntimeError("Open this notebook inside the existing LeadLoom AI repository")
for source in ("week-04/src", "week-07/src", "week-10/src"):
    sys.path.insert(0, str(root / source))

# The runner supplies this only during managed notebook execution.
expected_python = os.environ.get("LEADLOOM_NOTEBOOK_PYTHON")
if expected_python:
    assert Path(sys.executable).resolve() == Path(expected_python).resolve()
print("Python:", sys.version.split()[0])

from leadloom_fpr.audit import run_validation
from leadloom_fpr.reporting import validate_evidence, render_visuals, insights_markdown
from IPython.display import HTML, Markdown, display

evidence = run_validation(root)
validate_evidence(evidence)
saved = json.loads((root / "week-10/reports/frozen_model_validation.json").read_text(encoding="utf-8"))
assert evidence == saved, "Fresh notebook results differ from M1 evidence"
print("Protected input hashes, historical SQL, chronological cohorts, frozen model and CRM export: reconciled.")
print("Historical split counts:", evidence["cohort_counts"])
print("No training or threshold optimization performed.")"""),
        md("""## Historical test acceptance check

FPR is the number of actual non-converters mistakenly scored high divided by
all actual non-converters: FP / (FP + TN). The threshold is fixed by the brief.
It is not the proportion of all new leads given high priority."""),
        code("""test = evidence["historical_test"]
validation = evidence["historical_validation"]
tn, fp, fn, tp = (test[k] for k in ("tn", "fp", "fn", "tp"))
fpr = fp / (fp + tn)
assert abs(fpr - test["fpr"]) < 1e-12
assert test["score_threshold"] == 60 and fpr < 0.25
print(f"Historical test rows: {test['records']:,}")
print(f"TN={tn:,} | FP={fp:,} | FN={fn:,} | TP={tp:,}")
print(f"FPR = {fp:,} / ({fp:,} + {tn:,}) = {fpr:.6%}")
print(f"Acceptance: PASS; margin below strict limit = {100*(0.25-fpr):.2f} percentage points")
print(f"Test AUC = {test['roc_auc']:.6f}; precision = {test['precision']:.2%}; recall = {test['recall']:.2%}")
print(f"Validation FPR at the same fixed threshold = {validation['fpr']:.4%}")"""),
        md("""## New lead scoring — operational reference

The new dataset has no known outcomes. Counts below show predicted priorities,
not observed conversions or evidence of new-cohort model accuracy."""),
        code("""scored = evidence["new_leads_predicted_only"]
assert not scored["classification_metrics_applicable"]
assert sum(scored["priority_counts"].values()) == scored["records"] == 5000
for label, count in scored["priority_counts"].items():
    print(f"{label}: {count:,} ({count/scored['records']:.2%})")
print("No FPR, AUC, accuracy, precision or recall computed on new leads.")"""),
        md("## Business questions, visual evidence and limitations"),
        code("display(HTML(render_visuals(evidence)))"),
        code("display(Markdown(insights_markdown(evidence)))"),
        md("""## Reproduction and limitations

Execute all cells in the existing LeadLoom AI environment. The notebook reruns
the frozen model, source and CRM checks in memory. Data and model files are not
included in the submission ZIP to protect row-level material. The new-lead
outcomes and actual seller capacity are unknown. Engagement timing must be
validated before a real-world pilot; no revenue uplift is claimed."""),
    ])
    notebook.metadata.kernelspec = {
        "name": "python3", "display_name": "Python 3 (LeadLoom AI environment)",
        "language": "python",
    }
    notebook.metadata.language_info = {"name": "python", "version": sys.version.split()[0]}

    # A unique temporary kernelspec prevents accidental use of a global kernel.
    with tempfile.TemporaryDirectory(prefix="leadloom-kernel-") as folder:
        temporary = Path(folder)
        kernel = temporary / "kernels" / "leadloom-week10-local"
        kernel.mkdir(parents=True)
        (kernel / "kernel.json").write_text(json.dumps({
            "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
            "display_name": "LeadLoom Week 10 temporary kernel", "language": "python",
        }), encoding="utf-8")
        keys = ("JUPYTER_PATH", "LEADLOOM_NOTEBOOK_PYTHON")
        original = {key: os.environ.get(key) for key in keys}
        try:
            os.environ["JUPYTER_PATH"] = str(temporary) + (
                os.pathsep + original["JUPYTER_PATH"] if original["JUPYTER_PATH"] else ""
            )
            os.environ["LEADLOOM_NOTEBOOK_PYTHON"] = sys.executable
            client = NotebookClient(
                notebook, timeout=240, kernel_name="leadloom-week10-local",
                allow_errors=False, resources={"metadata": {"path": str(root)}},
            )
            executed = client.execute(cwd=str(root))
        finally:
            for key, value in original.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    # Rerunnable metadata must not depend on a temporary local kernelspec.
    executed.metadata.kernelspec = {
        "name": "python3", "display_name": "Python 3 (LeadLoom AI environment)",
        "language": "python",
    }
    code_cells = [cell for cell in executed.cells if cell.cell_type == "code"]
    if not code_cells or any(
        not isinstance(cell.execution_count, int) or cell.execution_count < 1
        or any(out.get("output_type") == "error" for out in cell.outputs)
        for cell in code_cells
    ):
        raise ValueError("Notebook was not successfully executed in a genuine kernel")
    nbformat.validate(executed)
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_suffix(".tmp")
    nbformat.write(executed, pending)
    pending.replace(destination)
    check = nbformat.read(destination, as_version=4)
    nbformat.validate(check)
    return {"executed": True, "code_cells": len(code_cells),
            "python_version": sys.version.split()[0], "error_outputs": 0}
