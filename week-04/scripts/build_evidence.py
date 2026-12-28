"""Build portable, evidence-backed notebooks and offline charts for Weeks 4–6."""

import argparse
import contextlib
import csv
import html
import io
import json
import os
from pathlib import Path

PARENT = Path(__file__).resolve().parents[2]

NOTES = {
    4: (
        "Model AUC ≥ 0.72 — refine, review and prove",
        "Use 12 months of synthetic B2B lead data. Reconcile raw CSVs to the Week 3 SQLite database, "
        "fit one-hot encoding (reference category omitted) and standardization on 7,960 training leads, "
        "then fit a fixed L2 logistic regression (C=1). Validate on 2,022 later leads and evaluate the "
        "unchanged model on 2,018 final test leads. The unlabelled 5,000 new leads cannot measure AUC; "
        "they are checked for scoring compatibility. No test-set tuning."),
    5: (
        "Feature importance — plan and draft",
        "Which available lead characteristics best distinguish converted leads? Document encoded "
        "log-odds coefficients and odds ratios (categorical reference level or one training SD for numeric "
        "features), plus ten-repeat validation permutation importance measured as ROC-AUC drop. "
        "Profile the 5,000 new leads for blanks, duplicate IDs, category coverage and training-IQR flags. "
        "No deletion, clipping or imputation was justified. IQR flags are retained and not necessarily errors."),
    6: (
        "Deep-dive analysis — refine and validate feature importance",
        "Recompute two training-period RFQ conversion observations independently from raw CSV and SQL, "
        "verify model logit reconstruction and coefficient/importance consistency, and analyze validation "
        "industry segments and a static-only sensitivity model. Do not use the test set to refine the "
        "frozen model."),
}
REPORT_NAMES = {4: "model_metrics.json", 5: "feature_importance.json", 6: "deep_dive.json"}
CODE = {
    4: """print("Chronological cohort results")
for split, m in r["metrics"].items():
    print(f"{split:12} n={m['records']:5} AUC={m['roc_auc']:.4f} FPR={m['fpr']:.2%} recall={m['recall']:.2%}")
print("Official Week 4:", "PASS" if r["acceptance"]["test_auc_at_least_0_72"] else "FAIL")
print("Raw CSV/SQLite reconciled:", r["raw_database_reconciled"])
print("Test confusion matrix: TN, FP, FN, TP:", [r["metrics"]["test"][k] for k in ("tn","fp","fn","tp")])
""",
    5: """print("Original-feature permutation importance (validation AUC drop)")
for row in r["permutation_importance"]:
    print(f"{row['feature']:22} {row['mean_auc_drop']:+.5f} ± {row['std_auc_drop']:.5f}")
print("\\nCoefficient evidence (log-odds and odds ratios)")
for row in r["coefficients"]:
    print(row["feature"], row["level"], row["reference_or_unit"], round(row["coefficient"],4), round(row["odds_ratio"],4))
print("\\nScoring file quality:", r["new_lead_quality"])
""",
    6: """for key, row in r["headline_raw"].items():
    print(f"RFQ {key}: {row['converted']}/{row['records']} = {row['rate']:.2%}; SQL matches: {r['headline_reconciliation']}")
for check in r["acceptance_checklist"]:
    print("MET" if check["met"] else "NOT MET", check["check"])
print("Full validation AUC:", round(r["sensitivity"]["full_feature_validation_auc"],4))
print("Static-only validation AUC:", round(r["sensitivity"]["static_only_validation_metrics"]["roc_auc"],4))
print("Maximum probability reconstruction error:", r["max_probability_reconstruction_error"])
""",
}
INSIGHTS = {
    4: lambda r: (
        f"Test ROC-AUC **{r['metrics']['test']['roc_auc']:.4f}** compares to the official threshold 0.72. "
        f"At score 60, FPR is **{r['metrics']['test']['fpr']:.2%}** and recall is "
        f"**{r['metrics']['test']['recall']:.2%}**. AUC measures ranking, not percentage accuracy. "
        "A high threshold can reduce unproductive calls while missing potentially converting leads. "
        "Retain the fixed threshold for acceptance; do not treat predictive probabilities as guaranteed sales."),
    5: lambda r: (
        f"Highest observed validation permutation importance: **{r['permutation_importance'][0]['feature']}** "
        f"(mean AUC drop {r['permutation_importance'][0]['mean_auc_drop']:.4f}). "
        "This is evidence of predictive contribution, not a causal effect. A small or negative permutation "
        "result indicates little measurable incremental contribution in this validation sample, not proof of "
        "no business value. Coefficient directions depend on coding, scaling and other predictors. "
        "Checklist for next week: six inputs ranked; coefficient mappings and odds ratios verified; "
        "permutation reproducible; two raw-source headlines reconciled; scoring-file quality and assumptions documented."),
    6: lambda r: (
        f"All {sum(c['met'] for c in r['acceptance_checklist'])}/{len(r['acceptance_checklist'])} "
        "feature-importance checks are met. The static-only model drops validation AUC by "
        f"**{r['sensitivity']['auc_difference']:.4f}**; confirm response time, RFQ count and website visits "
        "are available strictly before the scoring decision. If not, the full model is not "
        "deployment-ready. The sensitivity model is not a replacement for the accepted frozen model."),
}


def chart_html(week, r, reports):
    def esc(v):
        return html.escape(str(v))

    if week == 4:
        with (reports / "roc_curve.csv").open(encoding="utf-8") as f:
            points = list(csv.DictReader(f))
        coords = " ".join(f"{60+360*float(p['false_positive_rate']):.2f},{390-360*float(p['true_positive_rate']):.2f}" for p in points)
        return f"""<h2>Held-out ROC curve</h2><svg viewBox="0 0 480 450" role="img" aria-label="ROC curve">
        <path d="M60 30V390H420" stroke="#263b48" stroke-width="2" fill="none"/>
        <path d="M60 390L420 30" stroke="#8997a0" stroke-dasharray="6 6" fill="none"/>
        <polyline points="{coords}" fill="none" stroke="#087f83" stroke-width="3"/>
        <g font-size="14" fill="#223e4a"><text x="45" y="410">0</text><text x="415" y="410">1</text>
        <text x="35" y="35">1</text><text x="160" y="440">False-positive rate</text>
        <text x="20" y="220" transform="rotate(-90 20 220)">True-positive rate</text></g></svg>
        <p>Test AUC {r['metrics']['test']['roc_auc']:.4f}; diagonal = random ranking (AUC 0.5).</p>"""
    if week == 5:
        rows = r["permutation_importance"]
        mx = max(abs(p["mean_auc_drop"]) for p in rows)
        return "<h2>Validation feature importance</h2>" + "".join(
            f'<div class="barline"><span>{esc(p["feature"])}</span><div class="track"><div class="bar" style="width:{max(0, p["mean_auc_drop"])/mx*100:.2f}%"></div></div><b>{p["mean_auc_drop"]:+.4f}</b></div>'
            for p in rows) + "<p>Mean ROC-AUC drop after shuffling each original feature; negative values shown numerically (not as positive bars).</p>"
    s = r["sensitivity"]
    return "<h2>Validation sensitivity to feature availability</h2>" + "".join(
        f'<div class="barline"><span>{label}</span><div class="track"><div class="bar" style="width:{value*100:.2f}%"></div></div><b>{value:.4f}</b></div>'
        for label, value in [("Full model", s["full_feature_validation_auc"]),
                             ("Static-only", s["static_only_validation_metrics"]["roc_auc"])]) + "<p>Both evaluated on the same validation cohort; the final test set is not reused.</p>"


def build(week):
    root = PARENT / f"week-{week:02}"
    reports = root / "reports"
    r = json.loads((reports / REPORT_NAMES[week]).read_text(encoding="utf-8"))
    title, methodology = NOTES[week]
    source = (
        "import json\nfrom pathlib import Path\n"
        "root = Path.cwd()\n"
        "reports = root / 'reports' if (root / 'reports').is_dir() else root.parent / 'reports'\n"
        f"r = json.loads((reports / '{REPORT_NAMES[week]}').read_text(encoding='utf-8'))\n"
        + CODE[week]
    )
    # Execute the authored Python evidence cell in the week folder, capturing real output.
    old = Path.cwd()
    buffer = io.StringIO()
    try:
        os.chdir(root)
        with contextlib.redirect_stdout(buffer):
            exec(compile(source, "<notebook-evidence>", "exec"), {})
    finally:
        os.chdir(old)
    output = buffer.getvalue().replace("\\n", "\n")
    def md(text):
        return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}
    cells = [md(f"# LeadLoom AI | Week {week}\n## {title}\nSankarshan C N · Cynaris Solutions"),
             md("### Business question and methodology\n" + methodology),
             {"cell_type": "code", "execution_count": 1, "metadata": {},
              "source": source.splitlines(keepends=True),
              "outputs": [{"output_type": "stream", "name": "stdout", "text": output.splitlines(keepends=True)}]},
             md("### Business interpretation and assumptions\n" + INSIGHTS[week](r) +
                "\n\nSynthetic training data; predictive associations do not prove causation. "
                "Open the accompanying HTML evidence report for visualization. Source and model computation are in the scripts and source modules.")]
    for i, cell in enumerate(cells):
        cell["id"] = f"w{week}-cell-{i}"
    notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                  "language_info": {"name": "python", "version": "3.11"}}, "nbformat": 4, "nbformat_minor": 5}
    notebooks = root / "notebooks"
    notebooks.mkdir(exist_ok=True)
    (notebooks / f"week_{week:02}_analysis.ipynb").write_text(json.dumps(notebook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    insight = INSIGHTS[week](r).replace("**", "")
    (root / "docs" / "insights_note.md").write_text(
        f"# Week {week} — {title}\n\n## Methodology\n{methodology}\n\n## Evidence and business implications\n{insight}\n\n"
        f"Evidence: reports/{REPORT_NAMES[week]}, notebook, test log. Confirm local execution before submission.\n", encoding="utf-8")
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>LeadLoom AI Week {week}</title>
    <style>body{{font:16px/1.55 system-ui;color:#173044;background:#edf3f5;margin:0}}main{{max-width:900px;margin:auto;background:#fff;padding:36px}}h1{{line-height:1.2}}h2{{border-bottom:2px solid #cde1e6;padding-bottom:8px}}header{{background:#e6f4f4;border-left:5px solid #087f83;padding:20px}}svg{{max-width:480px;width:100%;display:block}}.barline{{display:grid;grid-template-columns:minmax(110px,180px) 1fr 72px;gap:8px;align-items:center;margin:14px 0}}.track{{background:#edf2f4;height:18px}}.bar{{background:#087f83;height:100%}}pre{{background:#f2f6f8;padding:18px;white-space:pre-wrap;overflow-wrap:anywhere}}@media(max-width:500px){{main{{padding:12px}}.barline{{grid-template-columns:110px 1fr 60px;font-size:12px}}}}</style>
    <main><header><b>LEADLOOM AI · CYNARIS SOLUTIONS · WEEK {week:02}</b><h1>{html.escape(title)}</h1><p>Sankarshan C N</p></header>
    <h2>Methodology</h2><p>{html.escape(methodology)}</p>{chart_html(week,r,reports)}
    <h2>Computed evidence</h2><pre>{html.escape(output)}</pre><h2>Insights and limitations</h2><p>{html.escape(insight)}</p>
    <p>Data is synthetic. All findings depend on the documented split and feature-time assumptions.</p></main></html>"""
    (reports / f"week_{week:02}_evidence.html").write_text(page, encoding="utf-8")
    print(f"Week {week}: notebook evidence cell executed and HTML generated")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--week", type=int, choices=(4, 5, 6), required=True)
    build(parser.parse_args().week)
