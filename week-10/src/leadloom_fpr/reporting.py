"""Aggregate-only Week 10 evidence checks, charts and business insights."""

import html
import math

from .metrics import FPR_LIMIT, SCORE_THRESHOLD, THRESHOLD, meets_fpr_target


def percent(value: float, digits: int = 2) -> str:
    return f"{100 * value:.{digits}f}%"


def _close(actual: float, expected: float, label: str) -> None:
    if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError(f"Evidence does not reconcile: {label}")


def _validate_historical(t: dict, count: int) -> None:
    cells = [t[key] for key in ("tn", "fp", "fn", "tp")]
    if any(type(value) is not int or value < 0 for value in cells):
        raise ValueError("Confusion matrix counts must be non-negative integers")
    tn, fp, fn, tp = cells
    if min(tn + fp, fn + tp) <= 0 or sum(cells) != t["records"] or t["records"] != count:
        raise ValueError("Historical cohort counts or classes do not reconcile")
    if t["converted"] != fn + tp or t["actual_negative"] != tn + fp:
        raise ValueError("Historical class totals do not reconcile")
    if t["predicted_positive"] != fp + tp:
        raise ValueError("Predicted-positive total does not reconcile")
    for key, expected in {
        "threshold": THRESHOLD, "score_threshold": SCORE_THRESHOLD,
        "fpr_limit": FPR_LIMIT, "fpr": fp / (fp + tn),
        "fnr": fn / (fn + tp), "specificity": tn / (tn + fp),
        "recall": tp / (fn + tp), "precision": tp / (tp + fp) if tp + fp else 0.0,
        "accuracy": (tn + tp) / count,
        "fpr_margin_percentage_points": 100 * (FPR_LIMIT - fp / (fp + tn)),
    }.items():
        _close(t[key], expected, key)
    for key in ("roc_auc", "average_precision", "brier_score"):
        if not math.isfinite(t[key]) or not 0 <= t[key] <= 1:
            raise ValueError(f"Invalid {key}")
    if t["fpr_acceptance"] is not meets_fpr_target(t["fpr"]):
        raise ValueError("FPR acceptance incorrectly recorded")


def validate_evidence(evidence: dict) -> None:
    """Validate the M1 aggregate contract before generating deliverables."""
    if evidence["status"] != "PASS":
        raise ValueError("Week 10 M1 has not passed")
    method = evidence["methodology"]
    for name in (
        "no_retraining", "no_test_threshold_tuning", "protected_inputs_unchanged",
        "historical_raw_sql_reconciled", "cohort_ids_disjoint", "cohort_dates_chronological",
        "model_parameters_verified", "week04_test_and_validation_metrics_reconciled",
    ):
        if method.get(name) is not True:
            raise ValueError(f"Missing M1 verification: {name}")
    cohorts = evidence["cohort_counts"]
    _validate_historical(evidence["historical_test"], cohorts["test"])
    _validate_historical(evidence["historical_validation"], cohorts["validation"])
    t = evidence["historical_test"]
    if not meets_fpr_target(t["fpr"]) or t["roc_auc"] < 0.72:
        raise ValueError("Official numerical thresholds are not met")
    if evidence["acceptance"].get("test_fpr_below_0_25_at_score_60") is not True:
        raise ValueError("Recorded official FPR acceptance is inconsistent")
    if evidence["acceptance"].get("test_auc_at_least_0_72") is not True:
        raise ValueError("Recorded AUC acceptance is inconsistent")
    scored = evidence["new_leads_predicted_only"]
    if scored["records"] != 5000 or scored["unique_ids"] != 5000:
        raise ValueError("Expected 5,000 distinct unlabelled new leads")
    if scored["classification_metrics_applicable"] is not False:
        raise ValueError("Unlabelled new leads cannot have classification metrics")
    if scored["export_reconciled_to_frozen_model"] is not True:
        raise ValueError("CRM export does not have verified provenance")
    if set(scored) & {"fpr", "roc_auc", "accuracy", "precision", "recall", "confusion_matrix"}:
        raise ValueError("Classification metrics must not be reported for new leads")
    counts = scored["priority_counts"]
    if set(counts) != {"High", "Medium", "Low"} or any(
        type(v) is not int or v < 0 for v in counts.values()
    ) or sum(counts.values()) != scored["records"]:
        raise ValueError("Priority counts do not reconcile")
    bins = scored["score_distribution"]
    if len(bins) != 10 or any(type(b["count"]) is not int or b["count"] < 0 for b in bins):
        raise ValueError("Invalid score histogram")
    if sum(b["count"] for b in bins) != scored["records"]:
        raise ValueError("Score histogram counts do not reconcile")
    if sum(b["count"] for b in bins[6:]) != counts["High"]:
        raise ValueError("High-priority histogram bins do not reconcile")
    if sum(b["count"] for b in bins[4:6]) != counts["Medium"]:
        raise ValueError("Medium-priority histogram bins do not reconcile")
    if sum(b["count"] for b in bins[:4]) != counts["Low"]:
        raise ValueError("Low-priority histogram bins do not reconcile")
    if not 0 <= scored["score_min"] <= scored["score_mean"] <= scored["score_max"] <= 100:
        raise ValueError("Invalid new-lead score range")


STYLE = """
.ll10{--ink:#172c40;--muted:#4c6277;--line:#d7e2eb;--teal:#087e81;
--cyan:#d9f2f1;--navy:#12324b;--amber:#be641b;--paper:#fff;
font-family:system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
font-size:16px;color:var(--ink);line-height:1.55;max-width:1180px;margin:auto}
.ll10 *{box-sizing:border-box}.ll10 h1,.ll10 h2,.ll10 h3,.ll10 p{margin:0}
.ll10 .hero{padding:34px 36px;background:var(--navy);color:white;border-radius:18px 18px 0 0}
.ll10 .hero p{color:#c6e0e4;margin-top:12px;max-width:820px}
.ll10 .hero h1{font-size:clamp(24px,4vw,38px);line-height:1.22}
.ll10 .eyebrow{font-size:13px;letter-spacing:.07em;font-weight:700;color:#a0e9e3;text-transform:uppercase}
.ll10 .body{background:#f1f6f8;padding:24px;border-radius:0 0 18px 18px}
.ll10 .badge{display:inline-block;color:#106565;background:#d6f4ec;border:1px solid #8fd8c5;
border-radius:8px;padding:5px 10px;font-weight:700;font-size:14px;margin-bottom:12px}
.ll10 .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:18px}
.ll10 .kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.ll10 .card{border:1px solid var(--line);background:var(--paper);border-radius:12px;padding:20px;min-width:0}
.ll10 .kpi .value{font-variant-numeric:tabular-nums;font-size:clamp(23px,3vw,33px);font-weight:800;color:var(--navy)}
.ll10 .label{color:var(--muted);font-weight:600;font-size:13px}
.ll10 .sub{color:var(--muted);font-size:14px;margin-top:7px;line-height:1.5}
.ll10 h2{font-size:20px;line-height:1.3;margin-bottom:8px;color:var(--navy)}
.ll10 h3{font-size:16px;color:var(--navy)}.ll10 .full{grid-column:1/-1}
.ll10 .barrow{display:grid;grid-template-columns:minmax(100px,1fr) minmax(70px,2fr) 70px;
gap:10px;align-items:center;margin:13px 0}
.ll10 .barrow .n{text-align:right;font-variant-numeric:tabular-nums;font-weight:700}
.ll10 .track{position:relative;height:16px;border-radius:5px;background:#e9eff3;overflow:visible}
.ll10 .fill{display:block;height:100%;border-radius:5px;background:var(--teal)}
.ll10 .fill.orange{background:#b75e19}.ll10 .fill.navy{background:#244f72}
.ll10 .target{position:absolute;top:-5px;bottom:-5px;width:3px;left:25%;background:#a24522;z-index:1}
.ll10 .axis{display:flex;justify-content:space-between;padding:2px;font-size:12px;color:var(--muted)}
.ll10 .matrix{width:100%;border-collapse:separate;border-spacing:6px;table-layout:fixed;margin:12px 0 8px}
.ll10 .matrix td,.ll10 .matrix th{padding:10px;text-align:center;font-size:13px;overflow-wrap:anywhere}
.ll10 .matrix th{font-weight:600;color:var(--muted)}.ll10 .matrix td{border-radius:8px;border:1px solid var(--line)}
.ll10 .matrix strong{display:block;font-size:24px;font-variant-numeric:tabular-nums;color:var(--navy)}
.ll10 .matrix .good{background:#e0f3ef}.ll10 .matrix .warn{background:#fff0db}
.ll10 .stack{height:32px;display:flex;border-radius:8px;overflow:hidden;margin:15px 0}
.ll10 .seg{min-width:0;height:100%;border-right:1px solid white}
.ll10 .seg.high,.ll10 .swatch.high{background:#087e81}.ll10 .seg.medium,.ll10 .swatch.medium{background:#d28c37}
.ll10 .seg.low,.ll10 .swatch.low{background:#52738d}
.ll10 .legend{list-style:none;padding:0;margin:12px 0}
.ll10 .legend li{display:grid;grid-template-columns:14px 1fr auto;gap:8px;align-items:center;margin:8px 0}
.ll10 .swatch{height:12px;width:12px;border-radius:3px}
.ll10 .hist{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:5px;margin-top:15px;
align-items:end}
.ll10 .bin{min-width:0;text-align:center}.ll10 .binbar{height:125px;display:flex;align-items:flex-end;
background:#edf2f5;border-radius:4px;overflow:hidden;margin:4px 0}
.ll10 .binbar div{width:100%;background:#52738d}.ll10 .binbar .high{background:#087e81}
.ll10 .binbar .medium{background:#d28c37}
.ll10 .bin strong,.ll10 .bin small{font-variant-numeric:tabular-nums;font-size:12px;color:var(--ink)}
.ll10 .callout{background:#edf7f6;border-left:4px solid var(--teal);padding:12px 14px;margin-top:13px;font-size:14px}
.ll10 .checktable{width:100%;border-collapse:collapse;margin-top:12px}
.ll10 .checktable th,.ll10 .checktable td{padding:10px 8px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
.ll10 .checktable th{font-size:13px;color:var(--muted)}
.ll10 .checktable td:last-child{color:#126860;font-weight:700}
.ll10 .bullets{padding-left:21px;margin-bottom:0}.ll10 .bullets li{margin:8px 0}
.ll10 .foot{font-size:13px;color:var(--muted);margin-top:17px}
@media(max-width:800px){.ll10 .kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.ll10 .grid{grid-template-columns:1fr}
.ll10 .body{padding:12px}.ll10 .hero{padding:24px}.ll10 .card{padding:15px}}
@media(max-width:410px){.ll10 .barrow{grid-template-columns:minmax(76px,1fr) minmax(50px,1.4fr) 54px;gap:5px;font-size:13px}
.ll10 .matrix td,.ll10 .matrix th{padding:6px;font-size:11px}.ll10 .matrix strong{font-size:20px}
.ll10 .hist{grid-template-columns:repeat(5,minmax(0,1fr));row-gap:12px}.ll10 .binbar{height:100px}}
@media print{.ll10 .card{break-inside:avoid}.ll10 .body{background:white;padding:10px}.ll10 .hero{print-color-adjust:exact}}
"""


def _bar(label: str, value: float, color: str = "", target: bool = False) -> str:
    marker = '<span class="target" title="25% maximum boundary"></span>' if target else ""
    return (
        f'<div class="barrow"><span>{html.escape(label)}</span>'
        f'<div class="track" role="img" aria-label="{html.escape(label)}: {percent(value)}">'
        f'<span class="fill {color}" style="width:{100*value:.8f}%"></span>{marker}</div>'
        f'<span class="n">{percent(value)}</span></div>'
    )


def _kpi(label: str, value: str, note: str) -> str:
    return (
        f'<div class="card kpi"><div class="label">{html.escape(label)}</div>'
        f'<div class="value">{html.escape(value)}</div><div class="sub">{html.escape(note)}</div></div>'
    )


def render_visuals(evidence: dict) -> str:
    """Chart panels shared by the standalone report and executed notebook."""
    validate_evidence(evidence)
    t, v, new = (evidence[k] for k in
                 ("historical_test", "historical_validation", "new_leads_predicted_only"))
    n = new["records"]
    counts = new["priority_counts"]
    priority_labels = {"High": "High | score ≥ 60", "Medium": "Medium | 40 ≤ score < 60", "Low": "Low | score < 40"}
    stacked = "".join(
        f'<div class="seg {key.lower()}" style="width:{100*counts[key]/n:.8f}%" '
        f'title="{html.escape(key)}: {counts[key]:,} ({percent(counts[key]/n)})"></div>'
        for key in ("High", "Medium", "Low")
    )
    legend = "".join(
        f'<li><span class="swatch {key.lower()}"></span><span>{html.escape(priority_labels[key])}</span>'
        f'<strong>{counts[key]:,} ({percent(counts[key]/n)})</strong></li>'
        for key in ("High", "Medium", "Low")
    )
    bins = [b["count"] for b in new["score_distribution"]]
    maximum = max(bins)
    histogram = "".join(
        f'<div class="bin"><strong>{count:,}</strong><div class="binbar" '
        f'role="img" aria-label="Score {i*10} to {(i+1)*10}: {count} leads">'
        f'<div class="{"high" if i>=6 else "medium" if i>=4 else "low"}" '
        f'style="height:{100*count/maximum:.8f}%"></div></div>'
        f'<small>{i*10}–{(i+1)*10}</small></div>'
        for i, count in enumerate(bins)
    )
    kpis = "".join([
        _kpi("Test false-positive rate", percent(t["fpr"]), "Strict requirement: <25%"),
        _kpi("Margin below limit", f'{t["fpr_margin_percentage_points"]:.2f} pp', "Percentage points"),
        _kpi("Test ROC-AUC", f'{t["roc_auc"]:.4f}', "Required: ≥0.72"),
        _kpi("Fixed score cutoff", str(t["score_threshold"]), "Inclusive: score ≥60"),
    ])
    return f"""
<style>{STYLE}</style>
<div class="ll10">
<header class="hero"><div class="eyebrow">LeadLoom AI · Week 10</div>
<h1>Threshold performance and sales prioritization</h1>
<p>IndiaMART B2B client context · synthetic historical outcomes and unlabelled scoring batch.
Fixed, previously trained model; no tuning on the test cohort.</p></header>
<div class="body"><span class="badge">PASS · Numerical acceptance criteria</span>
<div class="kpis">{kpis}</div>
<div class="grid">
<section class="card"><h2>Does score 60 satisfy the false-positive limit?</h2>
<p class="sub">Historical validation and held-out test cohorts. Vertical line marks the strict 25% boundary.</p>
{_bar("Validation",v["fpr"],"navy",True)}
{_bar("Held-out test",t["fpr"],"",True)}
<div class="axis"><span>0%</span><span>100%</span></div>
<div class="callout"><strong>{t["fp"]:,} false positives out of {t["actual_negative"]:,} actual non-converters.</strong>
Test FPR = {t["fp"]:,} ÷ {t["actual_negative"]:,} = {percent(t["fpr"],4)}.</div></section>
<section class="card"><h2>Which historical decisions were correct or missed?</h2>
<p class="sub">{t["records"]:,} labelled test leads · rows are actual outcomes; columns are predicted decisions.</p>
<table class="matrix" aria-label="Historical test confusion matrix"><thead>
<tr><th scope="col">Actual outcome</th><th scope="col">Not high<br>score &lt;60</th><th scope="col">High<br>score ≥60</th></tr></thead><tbody>
<tr><th scope="row">Did not convert</th><td class="good"><strong>{t["tn"]:,}</strong>True negative</td>
<td class="warn"><strong>{t["fp"]:,}</strong>False positive</td></tr>
<tr><th scope="row">Converted</th><td class="warn"><strong>{t["fn"]:,}</strong>False negative</td>
<td class="good"><strong>{t["tp"]:,}</strong>True positive</td></tr>
</tbody></table>
<p class="sub">Actual conversions: {t["converted"]:,}. Predicted high: {t["predicted_positive"]:,}.</p></section>
<section class="card full"><h2>What is the business trade-off at the fixed cutoff?</h2>
<p class="sub">Historical test rates with different denominators; the cutoff stays at 60.</p>
{_bar("Precision",t["precision"])}
{_bar("Recall",t["recall"],"navy")}
{_bar("Specificity",t["specificity"])}
{_bar("False-negative rate",t["fnr"],"orange")}
<div class="callout">Precision: {t["tp"]:,} / {t["predicted_positive"]:,} predicted high were actual conversions.
Recall: {t["tp"]:,} / {t["converted"]:,} actual conversions were identified.
The {t["fn"]:,} missed conversions ({percent(t["fnr"])}) justify a follow-up pathway for lower-scoring leads.</div>
</section>
<section class="card"><h2>How large is the proposed new-lead priority queue?</h2>
<p class="sub">{n:,} unlabelled leads. These are model scores only, not confirmed conversions.</p>
<div class="stack" role="img" aria-label="New-lead priority distribution">{stacked}</div>
<ul class="legend">{legend}</ul>
<div class="callout">The high-priority queue is {counts["High"]:,} leads ({percent(counts["High"]/n)}).
The score-40 boundary is an operational proposal, not an acceptance criterion.</div></section>
<section class="card"><h2>Where do the new lead scores concentrate?</h2>
<p class="sub">Count by 10-point score bin. The last bin includes score 100.</p>
<div class="hist">{histogram}</div>
<p class="sub">Mean score: {new["score_mean"]:.2f}; range {new["score_min"]:.2f}–{new["score_max"]:.2f}.
Teal bins are scores ≥60.</p></section>
<section class="card full"><h2>Acceptance evidence and scope</h2>
<table class="checktable"><thead><tr><th>Criterion / check</th><th>Reproducible evidence</th><th>Status</th></tr></thead><tbody>
<tr><td>False-positive rate &lt;25% at score 60</td><td>{percent(t["fpr"],4)}; held-out test n={t["records"]:,}</td><td>Met</td></tr>
<tr><td>Consistent frozen model</td><td>Model, source, database hashes verified; Week 4 metrics reconciled</td><td>Met</td></tr>
<tr><td>New lead scoring reference cohort</td><td>{new["unique_ids"]:,} unique IDs; existing CRM export reconciled</td><td>Met</td></tr>
<tr><td>Model AUC ≥0.72 (related project criterion)</td><td>{t["roc_auc"]:.6f} on the same labelled test cohort</td><td>Met</td></tr>
</tbody></table>
<h3 style="margin-top:16px">Interpretation and recommended next steps</h3><ul class="bullets">
<li>Start a controlled, capacity-aware pilot for high-priority leads; measure actual outcomes before claiming lift.</li>
<li>Retain a medium/low-priority nurture path rather than treating score below 60 as an automatic rejection.</li>
<li>Verify engagement-feature availability at prediction time, then monitor observed FPR, recall and calibration.</li>
</ul><p class="sub">Synthetic data cannot establish real-world IndiaMART performance. The new-lead dataset has no observed conversion outcomes;
AUC, FPR, accuracy, precision and recall are not calculated on that batch.</p></section></div>
<p class="foot">Evidence: week-10/reports/frozen_model_validation.json. Historical: p207_leads.csv.
Operational scoring: p207_new_leads_to_score.csv. Inputs retained locally; no row-level records in this report.</p>
</div></div>"""


def render_html(evidence: dict) -> str:
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>LeadLoom AI | Week 10 evidence</title>'
        '<style>body{margin:0;padding:16px;background:#e8f0f3}@media(max-width:600px){body{padding:0}}</style>'
        '</head><body>' + render_visuals(evidence) + '</body></html>'
    )


def insights_markdown(evidence: dict) -> str:
    validate_evidence(evidence)
    t, v, new = (evidence[k] for k in ("historical_test", "historical_validation", "new_leads_predicted_only"))
    high = new["priority_counts"]["High"]
    medium = new["priority_counts"]["Medium"]
    low = new["priority_counts"]["Low"]
    return f"""# Week 10 — Insights note

**Project:** LeadLoom AI | IndiaMART B2B client context  
**Scope:** synthetic project datasets; not actual IndiaMART operational performance.

## Acceptance result

The fixed model achieved a held-out false-positive rate of **{percent(t["fpr"],4)}**
at score ≥60, against the strict requirement of less than 25%.
The margin is **{t["fpr_margin_percentage_points"]:.2f} percentage points**.
There were {t["fp"]:,} false positives among {t["actual_negative"]:,} actual
non-converters ({t["fp"]:,} / ({t["fp"]:,} + {t["tn"]:,})).
The validation FPR at the same cutoff was {percent(v["fpr"],4)}; no threshold
or model selection was performed using the test data.

## Historical decision trade-off

| Measure | Held-out result |
|---|---:|
| Records | {t["records"]:,} |
| ROC-AUC | {t["roc_auc"]:.6f} |
| True negatives / false positives | {t["tn"]:,} / {t["fp"]:,} |
| False negatives / true positives | {t["fn"]:,} / {t["tp"]:,} |
| Precision | {percent(t["precision"])} |
| Recall | {percent(t["recall"])} |
| Specificity | {percent(t["specificity"])} |
| False-negative rate | {percent(t["fnr"])} |

The fixed cutoff identifies {t["tp"]:,} of {t["converted"]:,} actual historical
conversions but misses {t["fn"]:,}. A low false-positive rate does not mean most
actual conversions are captured. Keep a follow-up pathway for leads below 60.

## Operational scoring (predictions only)

The {new["records"]:,} unlabelled new leads contain {high:,} high-priority
({percent(high/new["records"])}), {medium:,} medium-priority
({percent(medium/new["records"])}), and {low:,} low-priority
({percent(low/new["records"])}). The scores describe predicted prioritization;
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
"""
