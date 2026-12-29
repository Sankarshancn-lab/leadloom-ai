"""Render a private, aggregate-only, interactive dashboard from verified evidence."""
import html
import json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / "templates/dashboard.html"


def table(rows, fields):
    return "".join("<tr>" + "".join(f"<td>{html.escape(str(formatter(row[key])))}</td>"
                                   for key, formatter in fields) + "</tr>" for row in rows)


def render(data, destination):
    """Embed aggregate evidence only; safely escape JSON script delimiters."""
    payload = json.dumps(data["industry_cohorts"], ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    t = data["test_metrics"]
    observed = data["historical_observed"]
    overall = data["scoring_predicted"]
    h = overall["priority_counts"]["High"]
    fmt = lambda v: f"{v:,}"
    seg_fields = [("industry", str), ("leads", fmt), ("mean_score", lambda x: f"{x:.1f}"), ("high_priority", fmt)]
    importance = table(data["feature_importance"], [("feature", str), ("mean_auc_drop", lambda x: f"{x:+.4f}")])
    values = {
        "PAYLOAD": payload,
        "OPTIONS": "".join(f'<option>{html.escape(row["name"])}</option>' for row in data["industry_cohorts"]),
        "TOTAL": fmt(overall["leads"]), "HIGH": fmt(h), "MEAN": f"{overall['mean_score']:.1f}",
        "HIGH_SHARE": f"{h/overall['leads']:.1%}",
        "OBS_LEADS": fmt(observed["leads"]), "OBS_CONV": fmt(observed["converted"]),
        "OBS_RATE": f"{observed['conversion_rate']:.2%}", "AUC": f"{t['roc_auc']:.4f}",
        "FPR": f"{t['fpr']:.2%}", "RECALL": f"{t['recall']:.2%}", "PRECISION": f"{t['precision']:.2%}",
        "INDUSTRIES": table(data["industry_summary"], seg_fields),
        "IMPORTANCE": importance,
        "PRIORITY": "".join(f'<div class="statline"><span>{p}</span><i><b style="width:{n/overall["leads"]*100:.3f}%"></b></i><strong>{n:,}</strong></div>' for p,n in overall["priority_counts"].items()),
        "BINS": "".join(f'<div class="statline"><span>{html.escape(b["label"])}</span><i><b style="width:{b["count"]/max(x["count"] for x in overall["score_bins"])*100:.3f}%"></b></i><strong>{b["count"]:,}</strong></div>' for b in overall["score_bins"]),
    }
    page = TEMPLATE.read_text(encoding="utf-8")
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)
    if "{{" in page:
        raise ValueError("Unresolved dashboard placeholders")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
