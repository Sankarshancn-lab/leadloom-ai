"""Validate Week 8 evidence and generate the aggregate-only dashboard."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
sys.path[:0] = [str(ROOT / "src"), str(PARENT / "week-04/src"), str(PARENT / "week-07/src"), str(PARENT / "week-08/src")]
from leadloom_narrative.analytics import build_analytics
from leadloom_dashboard.dashboard import render

def main():
    actual = build_analytics(PARENT)
    saved = json.loads((PARENT / "week-08/reports/narrative_metrics.json").read_text(encoding="utf-8"))
    if actual != saved:
        raise ValueError("Week 8 evidence differs from recomputation")
    render(saved, ROOT / "reports/dashboard_v1.html")
    checklist = [
        {"check": "Two historical headline counts reconcile raw-to-SQL", "status": "met", "evidence": "Week 8 narrative_metrics.json, historical_observed and raw_reconciliation"},
        {"check": "5,000 CRM scores and priorities reconcile", "status": "met", "evidence": "Week 7 crm_export_evidence.json; Week 8 scoring_predicted"},
        {"check": "Model criteria and feature importance match frozen model", "status": "met", "evidence": "Week 4 model_metrics.json; Week 5 feature_importance.json"},
        {"check": "Observed vs predicted metrics and assumptions distinguished", "status": "met", "evidence": "Week 9 notebook and dashboard limitations"},
        {"check": "Notebook with reproducible SQL code and business narrative", "status": "met", "evidence": "Week 9 notebook; generated code cell outputs"},
        {"check": "Dashboard v1 with aggregate KPIs and industry filter", "status": "met", "evidence": "reports/dashboard_v1.html; automated aggregation and HTML checks"},
        {"check": "External peer heuristic review and logged actual feedback", "status": "pending", "evidence": "docs/peer_review_form.md requires one real peer"},
    ]
    result = {"notebook_checks_met": True, "raw_reconciliation": actual["historical_observed"],
              "dashboard_generated": True, "checks": checklist, "peer_review_complete": False,
              "note": "Dashboard published as local static HTML; GitHub push and real peer review remain pending."}
    (ROOT / "reports/week09_status.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print("Week 9 dashboard generated; external peer review pending.")

if __name__ == "__main__":
    main()
