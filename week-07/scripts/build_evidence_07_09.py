"""Generate notebooks, insights notes and Week 7 chart evidence from computed artifacts."""
import argparse
import contextlib
import html
import io
import json
import os
from pathlib import Path

PARENT = Path(__file__).resolve().parents[2]

BOOTSTRAP = """from pathlib import Path
import json
import sqlite3
import csv
cwd = Path.cwd()
project = next((p for p in (cwd, *cwd.parents) if (p / 'week-04').is_dir() and (p / 'data').is_dir()), None)
if project is None:
    raise RuntimeError("Run from the LeadLoom AI project or a notebook subfolder")
def report(week, filename):
    return json.loads((project / f'week-{week:02}' / 'reports' / filename).read_text(encoding='utf-8'))
"""
CRM = """crm = report(7, 'crm_export_evidence.json')
print('Scored leads:', crm['records'])
print('Unique IDs:', crm['unique_ids'])
print('Priority:', crm['priority_counts'])
print('Mean score:', round(crm['score_mean'], 2))
print('Score bounds:', round(crm['score_min'], 2), round(crm['score_max'], 2))
print('CRM acceptance:', crm['acceptance_5000_scored'])
"""
SQL_HIST = """db = project / 'data/processed/leadloom.sqlite'
sql = (project / 'week-08/sql/historical_summary.sql').read_text(encoding='utf-8')
with sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True) as con:
    observed = con.execute(sql).fetchone()
with (project / 'data/raw/p207_leads.csv').open(encoding='utf-8-sig', newline='') as f:
    labels = [int(row['converted']) for row in csv.DictReader(f)]
assert observed[:2] == (len(labels), sum(labels))
print(f'Historical leads {observed[0]:,}; converted {observed[1]:,}; conversion {observed[2]:.3%}')
print('Both raw headline counts match SQL.')
"""
SQL_CRM = """from math import isclose
with sqlite3.connect(':memory:') as con:
    con.execute('CREATE TABLE scored_leads (industry TEXT, lead_score REAL, priority TEXT)')
    with (project / 'artifacts/crm_lead_scores.csv').open(encoding='utf-8', newline='') as f:
        con.executemany('INSERT INTO scored_leads VALUES (?, ?, ?)',
                        [(r['industry'], float(r['lead_score']), r['priority']) for r in csv.DictReader(f)])
    query = (project / 'week-08/sql/priority_summary.sql').read_text(encoding='utf-8')
    groups = con.execute(query).fetchall()
    industries = con.execute((project / 'week-08/sql/industry_summary.sql').read_text(encoding='utf-8')).fetchall()
assert sum(n for _, n, _ in groups) == crm['records']
assert {p:n for p,n,_ in groups} == crm['priority_counts']
for p,n,s in groups:
    print(f'{p:7} {n:5,} leads | mean score {s:.2f}')
print('Industry, total, mean score, high priority')
for industry, n, score, high in industries:
    print(f'{industry:15} {n:5,d} {score:7.2f} {high:5,d}')
"""
MODEL = """model = report(4, 'model_metrics.json')
t = model['metrics']['test']
print('Held-out test records:', t['records'])
print(f"ROC-AUC {t['roc_auc']:.4f}; FPR {t['fpr']:.2%}; precision {t['precision']:.2%}; recall {t['recall']:.2%}")
assert abs(t['fpr'] - t['fp']/(t['fp']+t['tn'])) < 1e-12
print('Confusion matrix TN FP FN TP:', [t[k] for k in ('tn','fp','fn','tp')])
print('Acceptance:', model['acceptance'])
importance = report(5, 'feature_importance.json')
for row in importance['permutation_importance']:
    print(row['feature'], round(row['mean_auc_drop'], 5))
print('New lead data quality:', importance['new_lead_quality']['missing_by_column'])
print('Duplicate IDs:', importance['new_lead_quality']['duplicate_ids'])
print('IQR flags:', {k:v['iqr_flags'] for k,v in importance['new_lead_quality']['numeric'].items()})
"""
FINAL = """status = report(9, 'week09_status.json')
for c in status['checks']:
    print(c['status'].upper(), c['check'])
print('Peer review:', 'complete' if status['peer_review_complete'] else 'PENDING — real reviewer required')
"""
def md(text):
    return {"cell_type":"markdown","metadata":{},"source":text.splitlines(keepends=True)}


def build(week):
    folder = PARENT / f"week-{week:02}"
    crm = json.loads((PARENT / "week-07/reports/crm_export_evidence.json").read_text(encoding="utf-8"))
    n = crm["records"]
    high = crm["priority_counts"]["High"]
    title = {7:"CRM batch scoring and export",8:"Business narrative — plan and draft",9:"Final business narrative and dashboard validation"}[week]
    cells = [md(f"# LeadLoom AI — Week {week:02}\n## {title}\nSankarshan C N · Cynaris Solutions"),
             md("## Business problem\nPrioritize B2B sales follow-up using estimated conversion probabilities. "
                "The supplied synthetic historical data contains 12,000 leads, and the new dataset contains 5,000 unlabeled leads. "
                "A score of 60 is the client threshold for acceptance; the secondary boundary of 40 is a proposed queue rule, not a client requirement.")]
    ingredients = [BOOTSTRAP+CRM]
    if week >= 8:
        ingredients += [SQL_HIST, MODEL, SQL_CRM]
    if week == 9:
        ingredients += [FINAL]
    old = Path.cwd()
    state = {}
    try:
        os.chdir(folder)
        for index, source in enumerate(ingredients, 1):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                exec(compile(source, "<authored-notebook-cell>", "exec"), state)
            cells.append({"cell_type":"code","execution_count":index,"metadata":{},"source":source.splitlines(keepends=True),
                          "outputs":[{"output_type":"stream","name":"stdout","text":buffer.getvalue().splitlines(keepends=True)}]})
    finally:
        os.chdir(old)
    notes = (f"## Findings and recommended actions\n"
             f"- **Prioritize {high:,} of {n:,} leads ({high/n:.1%}) for review**: a high score is not a guarantee of conversion. "
             "Use medium and low queues for capacity-based follow-up, not automatic rejection.\n"
             "- The model uses fixed logistic regression with one-hot encoding and training-only standardization. "
             "The chronological training, validation and test cohorts contain 7,960, 2,022 and 2,018 leads respectively. "
             "The frozen test ROC-AUC is 0.7972 and false-positive rate is 8.85% at score 60; recall is only 43.61%. "
             "Do not optimize on the held-out test or claim that AUC is accuracy.\n"
             "- RFQ count contributes most to validation ranking; response time and enquiry type also matter. "
             "Importance and coefficients are associations, not causal proof.\n"
             "- No missing values or duplicate IDs in the new batch. IQR flags are not evidence of erroneous values; retain valid extremes. "
             "No imputation or deletion was needed.\n"
             "- The P207 data is synthetic. Actual new-lead conversion is unknown; historical conversion is not the predicted batch conversion rate. "
             "Confirm feature availability before the scoring event and monitor calibration, conversion and sales capacity after deployment.\n")
    cells.append(md(notes))
    if week >= 8:
        cells.append(md("## Acceptance checklist and inputs\n"
                        "- Historical counts and conversion: raw historical CSV and SQL query.\n"
                        "- AUC ≥0.72 and FPR <25% at score 60: frozen Week 4 model report and confusion matrix.\n"
                        "- Feature importance: Week 5 report and Week 6 reconciliation.\n"
                        "- CRM export: all 5,000 unique IDs; score range, rank and probability consistency; Week 7 artifact.\n"
                        "- Narrative: business question, SQL evidence, insights, limitations and next steps.\n"
                        "- Week 9 dashboard and external peer review: separate dashboard HTML and review form. Actual peer feedback is pending."))
    for index, cell in enumerate(cells):
        cell["id"] = f"w{week}-cell-{index}"
    nb = {"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
          "language_info":{"name":"python","version":"3.11"}},"nbformat":4,"nbformat_minor":5}
    (folder / "notebooks" / f"week_{week:02}_analysis.ipynb").write_text(json.dumps(nb,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (folder / "docs/insights_note.md").write_text(f"# Week {week} — {title}\n\n"+notes,encoding="utf-8")
    if week == 7:
        counts = crm["priority_counts"]
        dist = crm["score_distribution"]
        def bars(items, denom):
            return "".join(f"<div class='row'><span>{html.escape(label)}</span><div class='track'><b style='width:{count/denom*100:.2f}%'></b></div><strong>{count:,}</strong></div>" for label,count in items)
        page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>LeadLoom AI Week 7 — CRM export</title>
<style>body{{font:16px/1.55 system-ui;color:#173044;background:#edf3f5;margin:0}}main{{max-width:900px;margin:auto;background:white;padding:32px}}header{{background:#e6f4f4;border-left:5px solid #087f83;padding:20px}}h2{{border-bottom:2px solid #cde1e6}}.row{{display:grid;grid-template-columns:100px 1fr 70px;gap:12px;margin:10px 0}}.track{{background:#edf2f4;height:18px;margin-top:4px}}.track b{{background:#087f83;height:100%;display:block}}.row strong{{text-align:right}}.note{{padding:14px;background:#fff7e5}}@media(max-width:500px){{main{{padding:12px}}}}</style><main>
<header><b>LEADLOOM AI · WEEK 07</b><h1>CRM export — 5,000 scored leads</h1><p>Sankarshan C N · Cynaris Solutions</p></header>
<h2>Acceptance evidence</h2><p>{n:,} rows and {crm['unique_ids']:,} unique IDs; source fields preserved, rank and probability-score consistency checked. Mean score {crm['score_mean']:.2f}, range {crm['score_min']:.2f}–{crm['score_max']:.2f}. Model reused without retraining.</p>
<h2>How many leads belong in each follow-up queue?</h2>{bars(list(counts.items()), n)}<p>High priority: {high:,} ({high/n:.2%}). High ≥60, Medium 40–&lt;60, Low &lt;40.</p>
<h2>How are scores distributed?</h2>{bars([(x['label'],x['count']) for x in dist],max(x['count'] for x in dist))}<p>Counts by 10-point bands; last includes 100. Scale relative to largest bin.</p>
<div class="note">Scores are predictions for synthetic data, not recorded conversions. The 40 boundary is proposed; engagement features must precede prediction.</div></main></html>"""
        (folder / "reports/week_07_evidence.html").write_text(page,encoding="utf-8")
    print(f"Week {week} notebook generated with {len(ingredients)} executed Python evidence cells")

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--week",type=int,choices=(7,8,9),required=True)
    build(parser.parse_args().week)
