"""Evidence-backed Week 11 review materials, gap register and narrative."""

import csv
import html
import io
import json
import posixpath
from pathlib import Path

from .aggregates import compare
from .criteria import manifest, set_criterion
from leadloom_fpr.reporting import percent

CONSOLIDATED = "week-11/notebooks/week_11_consolidated.ipynb"
FINAL_CRITERIA = "week-11/reports/final_criteria_to_evidence.csv"

LINKS = {
    "AUC": ("week-04/reports/model_metrics.json", "week-10/reports/frozen_model_validation.json"),
    "IMPORTANCE": ("week-05/reports/feature_importance.json", "week-05/reports/coefficients.csv",
                   "week-05/reports/permutation_importance.csv"),
    "CRM": ("week-10/reports/frozen_model_validation.json", "week-08/reports/narrative_metrics.json"),
    "NOTEBOOK": (CONSOLIDATED,),
    "FPR": ("week-10/reports/frozen_model_validation.json", "week-10/reports/week_10_evidence.html"),
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def require_m3(root: Path) -> tuple[dict, list[dict], dict]:
    """Validate recorded M3 result and ensure its source evidence is current."""
    reports = root / "week-11/reports"
    status = read_json(reports / "week11_m3_status.json")
    evidence = read_json(reports / "integration_evidence.json")
    criteria = read_json(reports / "criteria_to_evidence.json")
    if status.get("status") != "PASS" or status.get("criteria_met") != 5 or status.get("criteria_total") != 5:
        raise ValueError("M3 must pass all five criteria before M4")
    if len(criteria) != 5 or any(row["status"] != "MET" for row in criteria):
        raise ValueError("M3 criteria table is incomplete")
    suites = evidence["regression"]
    if len(suites) != 11 or any(row["status"] != "PASS" for row in suites):
        raise ValueError("M3 regression suites are not all PASS")
    compare(sum(row["passed_tests"] for row in suites), status["regression_tests_passed"], "M3 test total")
    compare(manifest(root), read_json(reports / "artifact_manifest.json")["inputs"], "M3 protected inputs")
    t = evidence["frozen_model"]["historical_test"]
    compare(t["fpr"], status["historical_test_fpr"], "M3 FPR")
    compare(t["roc_auc"], status["historical_test_auc"], "M3 AUC")
    if t["fpr"] >= 0.25 or t["score_threshold"] != 60 or t["roc_auc"] < 0.72:
        raise ValueError("Official numerical criteria no longer met")
    return evidence, criteria, status


def final_criteria(rows: list[dict], notebook: dict) -> list[dict]:
    """Use the M3 criteria, adding the genuinely executed consolidated notebook."""
    updated = [dict(row) for row in rows]
    if notebook.get("executed") is not True or notebook.get("error_outputs") != 0:
        raise ValueError("Consolidated notebook did not genuinely execute")
    set_criterion(updated, "NOTEBOOK", "MET",
                  f"Consolidated business narrative; {notebook['code_cells']} real-kernel code cells, zero errors")
    for row in updated:
        row["evidence"] = "; ".join(LINKS[row["id"]])
        if row["id"] == "CRM":
            row["evidence"] += "; artifacts/crm_lead_scores.csv (local-only, not in ZIP)"
    return updated


def build_gaps(evidence: dict, notebook: dict) -> list[dict]:
    """Distinguish closed technical gaps and external dependencies."""
    t = evidence["frozen_model"]["historical_test"]
    return [
        {
            "priority": 1, "gap": "Consolidated, reproducible project narrative",
            "status": "CLOSED" if notebook.get("executed") and notebook.get("error_outputs") == 0 else "OPEN",
            "action_taken": "Integrated all five criteria in an actual-kernel notebook and review table.",
            "evidence": CONSOLIDATED + "; " + FINAL_CRITERIA,
            "remaining_action": "Use the consolidated notebook as the single project review entry point.",
            "owner": "Analyst",
        },
        {
            "priority": 2, "gap": "Authentic peer/mentor feedback and browser filter walkthrough",
            "status": "PARTLY CLOSED",
            "action_taken": "Prepared a client-perspective review form, request and expected filter results.",
            "evidence": "week-11/docs/mentor_review_form.md; week-11/docs/browser_filter_checks.md",
            "remaining_action": "Obtain real reviewer responses; test the browser filters and retain genuine evidence. No feedback invented.",
            "owner": "Analyst, peer and mentor",
        },
        {
            "priority": 3, "gap": "Prediction-time feature availability and operational validation",
            "status": "PARTLY CLOSED",
            "action_taken": f"Documented synthetic-data limitation and the fixed-cutoff trade-off: {t['fn']:,} historical missed conversions.",
            "evidence": "week-11/docs/operational_readiness.md; week-10/reports/week_10_evidence.html",
            "remaining_action": "Confirm event-time definitions and run a labelled, capacity-aware pilot before deployment; commercial outcomes unknown.",
            "owner": "Client process owner and analyst",
        },
    ]


def to_csv(rows: list[dict], fields=None) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields or tuple(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def narrative_markdown(evidence: dict) -> str:
    frozen, data = evidence["frozen_model"], evidence["business_narrative"]
    t, old = frozen["historical_test"], data["historical_observed"]
    batch = frozen["new_leads_predicted_only"]
    priorities = batch["priority_counts"]
    top = evidence["feature_importance"]["permutation_importance"]
    groups = data["industry_summary"]
    feature_rows = "\n".join(
        f'| {r["feature"]} | {r["mean_auc_drop"]:+.5f} | {r["std_auc_drop"]:.5f} | {r["repeats"]} |'
        for r in top
    )
    group_rows = "\n".join(
        f'| {r["industry"]} | {r["leads"]:,} | {r["mean_score"]:.2f} | {r["high_priority"]:,} | '
        f'{r["high_priority"]/r["leads"]:.2%} |' for r in groups
    )
    return f"""# LeadLoom AI — Consolidated business narrative

**Client context:** IndiaMART B2B marketplace. **Data:** synthetic training datasets;
not actual IndiaMART operational records or outcomes.

## Situation and model evidence

Sales teams need a consistent method to prioritize enquiries without confusing
estimated conversion probability with confirmed sales. The historical batch
contains {old["leads"]:,} labelled records and {old["converted"]:,} conversions
({percent(old["conversion_rate"])}). The frozen L2 logistic regression uses a
chronological train/validation/test split of {frozen["cohort_counts"]["training"]:,} /
{frozen["cohort_counts"]["validation"]:,} / {frozen["cohort_counts"]["test"]:,}.
Preprocessing was fitted on training data only.

| Held-out criterion or measure | Result |
|---|---:|
| Test ROC-AUC (required ≥0.72) | {t["roc_auc"]:.6f} |
| Test FPR at score ≥60 (required <25%) | {percent(t["fpr"],4)} |
| Margin below FPR limit | {t["fpr_margin_percentage_points"]:.2f} pp |
| Precision | {percent(t["precision"])} |
| Recall | {percent(t["recall"])} |
| Specificity | {percent(t["specificity"])} |
| True negatives / false positives | {t["tn"]:,} / {t["fp"]:,} |
| False negatives / true positives | {t["fn"]:,} / {t["tp"]:,} |

Both numerical acceptance criteria are met. At the prescribed cutoff,
{t["fn"]:,} of {t["converted"]:,} actual conversions are missed. FPR and recall
have different denominators; low FPR does not guarantee high recall.

## Which features contribute to ranking?

Validation-only permutation importance (mean and SD of ROC-AUC drop):

| Feature | Mean AUC drop | SD | Repeats |
|---|---:|---:|---:|
{feature_rows}

The strongest measured contribution is {top[0]["feature"]}; these are predictive
associations, not causal effects. Negative or small importance does not prove
a feature has no business value. The original encoded coefficients, reference
levels, standardized units and odds ratios are documented in Week 5.

## New-lead operational queue (predicted, not observed)

All {batch["records"]:,} distinct new leads have been reconciled to the frozen model.
High: **{priorities["High"]:,} ({priorities["High"]/batch["records"]:.2%})**;
medium: {priorities["Medium"]:,} ({priorities["Medium"]/batch["records"]:.2%});
low: {priorities["Low"]:,} ({priorities["Low"]/batch["records"]:.2%}).
The score-40 boundary is proposed, while score 60 is required by the brief.

| Industry | New leads | Mean score | High priority | High share |
|---|---:|---:|---:|---:|
{group_rows}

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
"""


def browser_checklist(evidence: dict) -> str:
    rows = evidence["business_narrative"]["industry_cohorts"]
    table = "\n".join(
        f'| {row["name"]} | {row["leads"]:,} | {row["priority_counts"]["High"]:,} | '
        f'{row["mean_score"]:.1f} | |' for row in rows
    )
    return f"""# Browser filter walkthrough — pending actual manual evidence

Open `week-09/reports/dashboard_v1.html` in a browser. These are verified
expected values; the rendering check passed in M3, but real interaction has not
been claimed. Change the industry dropdown to each option and compare the
displayed total, high-priority leads, mean score and distribution. Capture
screenshots or record actual observations.

| Filter option | Expected leads | Expected high | Expected mean | Actual / result |
|---|---:|---:|---:|---|
{table}

Also verify:

- [ ] Switching back to All industries restores its values.
- [ ] Priority counts and histogram update without a reload.
- [ ] Historical model metrics clearly remain full-cohort evidence.
- [ ] No console errors, clipping or misleading outcome labels.

Tester: ____________________  
Date: ____________________  
Evidence filenames: ____________________  
Actual feedback / issues: ____________________
"""


def review_html(evidence: dict, rows: list[dict], gaps: list[dict], status: dict) -> str:
    t = evidence["frozen_model"]["historical_test"]
    def link(path):
        href = posixpath.relpath(path, "week-11/reports")
        return f'<a href="{html.escape(href, quote=True)}">{html.escape(path)}</a>'
    criteria_rows = "".join(
        f'<tr><td>{html.escape(row["criterion"])}</td><td>{html.escape(row["result"])}'
        + ('<p class="local">CRM export is local-only; not included in this archive.</p>' if row["id"] == "CRM" else "")
        + "</td><td>" + "<br>".join(link(path) for path in LINKS[row["id"]])
        + f'</td><td><strong class="met">{html.escape(row["status"])}</strong></td></tr>'
        for row in rows
    )
    gap_rows = "".join(
        f'<tr><td>{row["priority"]}. {html.escape(row["gap"])}</td><td>{html.escape(row["status"])}</td>'
        f'<td>{html.escape(row["action_taken"])}</td><td>{html.escape(row["remaining_action"])}</td></tr>'
        for row in gaps
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LeadLoom AI | Week 11 integration review</title><style>
*{{box-sizing:border-box}}body{{background:#e9f1f4;color:#193049;font-family:system-ui,sans-serif;line-height:1.55;margin:0;padding:22px}}
main{{max-width:1280px;margin:auto}}header{{background:#12324b;color:white;padding:28px 32px;border-radius:14px}}
header p{{color:#c8e4e7;max-width:850px}}h1{{font-size:clamp(24px,4vw,36px);line-height:1.2;margin:6px 0}}
h2{{font-size:21px;margin:0 0 12px}}section{{background:white;border:1px solid #d5e3ea;border-radius:12px;margin:16px 0;padding:20px}}
.kpis{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:14px}}
.kpi{{background:white;border:1px solid #d5e3ea;border-radius:10px;padding:16px}}.kpi span{{display:block;color:#4c6277;font-size:13px}}
.kpi strong{{font-size:27px;color:#12324b}}table{{width:100%;border-collapse:collapse;font-size:14px}}
th,td{{padding:12px 9px;text-align:left;border-bottom:1px solid #d5e3ea;vertical-align:top;overflow-wrap:anywhere}}
th{{color:#4c6277;background:#edf5f6}}.met{{color:#087e81}}.local{{color:#75552e;font-size:13px}}a{{color:#086d74}}
.scroll{{overflow-x:auto}}.callout{{background:#eaf6f4;border-left:4px solid #087e81;padding:12px 14px;margin-top:12px}}
@media(max-width:760px){{body{{padding:8px}}header,section{{padding:16px}}.kpis{{grid-template-columns:repeat(2,1fr)}}table{{min-width:660px}}}}
</style></head><body><main><header><small>LeadLoom AI · Week 11</small>
<h1>Integration and client acceptance review</h1><p>IndiaMART B2B client context · synthetic data only.
Five technical criteria verified; genuine human review and portal submission are separate outstanding actions.</p></header>
<div class="kpis"><div class="kpi"><span>Technical criteria</span><strong>5/5</strong></div>
<div class="kpi"><span>Test ROC-AUC</span><strong>{t["roc_auc"]:.4f}</strong></div>
<div class="kpi"><span>FPR at score 60</span><strong>{percent(t["fpr"])}</strong></div>
<div class="kpi"><span>M3 regression tests</span><strong>{status["regression_tests_passed"]}</strong></div></div>
<section><h2>Criteria-to-evidence table</h2><div class="scroll"><table><thead><tr>
<th>Criterion</th><th>Verified result</th><th>Evidence</th><th>Status</th>
</tr></thead><tbody>{criteria_rows}</tbody></table></div></section>
<section><h2>Three prioritized gaps and next actions</h2><div class="scroll"><table><thead>
<tr><th>Gap</th><th>Status</th><th>Action taken</th><th>Remaining action</th></tr></thead>
<tbody>{gap_rows}</tbody></table></div>
<div class="callout">Technical acceptance is established for the provided synthetic datasets.
Live business impact is unknown; no real-world deployment or reviewer approval is claimed.</div></section>
<section><h2>Review materials</h2><ul>
<li>{link("week-11/docs/mentor_review_form.md")}</li>
<li>{link("week-11/docs/browser_filter_checks.md")}</li>
<li>{link("week-11/docs/operational_readiness.md")}</li>
<li>{link("week-11/docs/business_narrative.md")}</li>
<li>{link("week-09/reports/dashboard_v1.html")}</li>
</ul></section></main></body></html>"""
