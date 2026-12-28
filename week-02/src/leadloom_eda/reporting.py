"""Generate human-readable and machine-readable Week 2 evidence."""

import csv
import html
import json
from pathlib import Path


HYPOTHESES = [
    ("Response time", "response_band", "0–6 hours", ">24 hours",
     "Shorter observed response time may be associated with higher conversion odds; confirm timing and adjust for lead composition."),
    ("RFQ count", "rfq_count", "7", "0",
     "More RFQs may signal purchase intent if they are recorded before scoring; check for outcome leakage."),
    ("Company size", "company_size", "Medium", "Micro",
     "Company size may add predictive signal after adjusting for enquiry type and engagement."),
    ("Enquiry type", "enquiry_type", "Bulk quote", "Product info",
     "Bulk-quote enquiries may represent greater purchase intent; test the adjusted association."),
    ("Website visits", "visits_band", "21+ visits", "0–10 visits",
     "Website activity may signal engagement, provided visits are measured before the decision."),
]


def observations(result: dict) -> list[dict]:
    output = []
    for title, field, a, b, hypothesis in HYPOTHESES:
        by_group = {r["group"]: r for r in result["development_conversion"][field]}
        x, y = by_group[a], by_group[b]
        output.append({
            "title": title,
            "observation": f"{a}: {x['conversion_rate']:.2%} ({x['converted']:,}/{x['count']:,}); "
                           f"{b}: {y['conversion_rate']:.2%} ({y['converted']:,}/{y['count']:,}).",
            "hypothesis": hypothesis,
        })
    return output


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def table(headers: list[str], rows: list[list]) -> str:
    def esc(value):
        return html.escape(str(value))
    head = "".join(f"<th>{esc(v)}</th>" for v in headers)
    body = "".join("<tr>" + "".join(f"<td>{esc(v)}</td>" for v in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def chart(title: str, records: list[dict], value: str) -> str:
    bars = "".join(
        f'<div class="barrow"><span>{html.escape(r["group"])}</span>'
        f'<div class="track"><div class="bar" style="width:{100*r[value]:.4f}%"></div></div>'
        f'<strong>{r[value]:.1%}</strong><small>n={r["count"]:,}</small></div>'
        for r in records
    )
    return f'<section class="chart"><h3>{html.escape(title)}</h3>{bars}</section>'


def write_report(result: dict, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    obs = observations(result)
    result["observations"] = obs
    (output / "eda_profile.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_csv(output / "column_profile.csv", [
        {"source": name, **field} for name, source in result["sources"].items() for field in source["fields"]])
    write_csv(output / "numeric_summary.csv", [
        {"scope": scope, "feature": key, **stats} for scope, fields in result["numeric"].items() for key, stats in fields.items()])
    write_csv(output / "feature_distributions.csv", [
        {"scope": scope, "feature": field, **row} for scope, fields in result["distributions"].items()
        for field, records in fields.items() for row in records])
    write_csv(output / "development_conversion.csv", [
        {"feature": field, **row} for field, records in result["development_conversion"].items() for row in records])
    write_csv(output / "monthly_volume.csv", [
        {"month": month, "lead_count": count} for month, count in result["historical"]["monthly_counts"].items()])
    h, d = result["historical"], result["development"]
    total = int(h["target_counts"]["1"])
    sources = [[name, s["rows"], s["columns"], sum(f["null_count"] for f in s["fields"]),
                s["duplicate_rows"], s["duplicate_keys"]] for name, s in result["sources"].items()]
    numeric = [[scope, f, f"{s['mean']:.2f}", f"{s['median']:.2f}", s["min"], s["max"], s["iqr_outliers"]]
               for scope, fields in result["numeric"].items() for f, s in fields.items()]
    obs_html = "".join(f"<li><strong>{html.escape(o['title'])}:</strong> {html.escape(o['observation'])}"
                       f"<p><b>Hypothesis:</b> {html.escape(o['hypothesis'])}</p></li>" for o in obs)
    charts = "".join(chart(name.replace("_", " ").title() + " — conversion rate", records, "conversion_rate")
                     for name, records in result["development_conversion"].items())
    dist_charts = "".join(chart(f"{scope.title()} — {name.replace('_', ' ')} share", records, "share")
                          for scope, fields in result["distributions"].items()
                          for name, records in fields.items())
    fields_table = table(["Source", "Column", "Inferred type", "Missing", "Distinct"],
                         [[name, f["column"], f["dtype"], f["null_count"], f["unique_nonblank"]]
                          for name, s in result["sources"].items() for f in s["fields"]])
    document = f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8">
<title>LeadLoom AI | Week 2 EDA</title>
<style>
*{{box-sizing:border-box}}body{{font:15px/1.55 system-ui,sans-serif;color:#173044;background:#eef3f6;margin:0}}
main{{max-width:1100px;margin:auto;background:white;padding:36px}}h1,h2,h3{{line-height:1.2}}h1{{font-size:36px;margin:8px 0}}h2{{border-bottom:2px solid #cde1e6;padding-bottom:8px;margin-top:35px}}.eyebrow{{font-weight:650;color:#087f83}}.hero{{border-left:6px solid #087f83;padding:16px 24px;background:#f0f8f8}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:22px 0}}.kpi{{background:#edf6f7;padding:18px;border-radius:7px}}.kpi b{{font-size:28px;display:block;color:#075b69}}
table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:9px;text-align:left;border-bottom:1px solid #d9e3e9}}th{{background:#e3eff2}}.scroll{{overflow-x:auto}}
.charts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:16px}}.chart{{padding:16px;border:1px solid #dce6e9;border-radius:8px}}.chart h3{{font-size:16px;margin-top:0}}
.barrow{{display:grid;grid-template-columns:112px 1fr 50px 72px;align-items:center;gap:8px;margin:9px 0;font-size:12px}}.track{{background:#edf2f5;height:15px;border-radius:3px;overflow:hidden}}.bar{{background:#087f83;height:100%;border-radius:3px}}small{{color:#486373}}li{{margin:14px 0}}li p{{margin:3px 0}}.note{{background:#fff7e5;border-left:4px solid #ba7a14;padding:14px}}
@media(max-width:650px){{main{{padding:16px}}.charts{{grid-template-columns:1fr}}.barrow{{grid-template-columns:86px 1fr 42px 64px}}}}
@media print{{body{{background:white}}main{{padding:0}}.chart,table,li{{break-inside:avoid}}.bar{{print-color-adjust:exact;-webkit-print-color-adjust:exact}}}}
</style><main><div class="hero"><div class="eyebrow">CYNARIS SOLUTIONS · INDIAMART B2B · WEEK 02</div>
<h1>LeadLoom AI — Data Exploration</h1><p>Stakeholder brief review, data dimensions, distributions and initial hypotheses. Sankarshan C N.</p></div>
<div class="kpis"><div class="kpi"><b>{h['records']:,}</b>Historical leads</div><div class="kpi"><b>{result['new']['records']:,}</b>New leads</div><div class="kpi"><b>{total/h['records']:.2%}</b>Historical conversion</div><div class="kpi"><b>{d['records']:,}</b>Development-period leads</div></div>
<h2>1. Brief and analysis scope</h2><p>Build a logistic regression lead score (0–100), deliver a CRM-ready file for 5,000 leads and a business-oriented Jupyter notebook. Final acceptance: test ROC-AUC ≥0.72, documented feature importance and false-positive rate &lt;25% at threshold 60. This week explores data; no final model or export is claimed.</p>
<p>History: {h['date_start']} to {h['date_end']}. Entire historical and new cohorts are profiled without model fitting. Outcome-linked segment analysis uses only dates before {d['cutoff_exclusive']} ({d['converted']:,} conversions). Later records are reserved for subsequent validation and final testing; aggregate target totals were already known in Week 1.</p>
<h2>2. Source inventory and quality</h2><div class="scroll">{table(['Source','Rows','Columns','Missing cells','Duplicate rows','Duplicate IDs'],sources)}</div><p>All P207 predictors passed required-field, schema, unique-ID, numeric finiteness/nonnegativity and binary label checks. No overlap between historical and new IDs. Supplementary DA files are profiled but not joined; no documented lead join key. Types below are inferred from CSV text; RFQ is parsed as an integer despite the dictionary description.</p>
<div class="scroll">{fields_table}</div>
<h2>3. Key distributions</h2><div class="scroll">{table(['Cohort','Feature','Mean','Median','Min','Max','IQR flags'],numeric)}</div><p>IQR flags are exploratory, not grounds for automatic deletion; exact quartiles and sample standard deviations are provided in the CSV.</p>
<h3>Monthly lead volumes</h3><div class="scroll">{table(['Month','Leads'],[[m,n] for m,n in h['monthly_counts'].items()])}</div>
<div class="charts">{dist_charts}</div>
<h2>4. Five initial observations and hypotheses</h2><div class="note">These patterns are descriptive training-period associations, not causal conclusions or final model performance. Confirm the timing of RFQ count, website visits and response time before deployment.</div>
<ol>{obs_html}</ol><div class="charts">{charts}</div>
<h2>5. Next steps and limitations</h2><p>Confirm the scope and measurement time for engagement features. Use the subsequent chronological validation and final test sets separately; fit preprocessing only on training data. P207 data is synthetic and fictional according to the provided dictionary; external generalization is not established. Do not infer real IndiaMART business performance from these records. Review numeric extremes and repeated predictor combinations before any cleaning rules.</p>
<p>Evidence: column_profile.csv, numeric_summary.csv, feature_distributions.csv, development_conversion.csv, monthly_volume.csv, eda_profile.json.</p></main></html>"""
    (output / "week_02_eda_report.html").write_text(document, encoding="utf-8")
