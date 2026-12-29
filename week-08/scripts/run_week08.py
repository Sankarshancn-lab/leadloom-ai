"""Create SQL-backed narrative evidence, without training or modifying the database."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
sys.path[:0] = [str(ROOT / "src"), str(PARENT / "week-04/src"), str(PARENT / "week-07/src")]
from leadloom_narrative.analytics import build_analytics

def main():
    result = build_analytics(PARENT)
    p = ROOT / "reports/narrative_metrics.json"
    p.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Historical raw / SQL reconciliation:", result["historical_observed"])
    print("Predicted priority counts:", result["scoring_predicted"]["priority_counts"])
    print("Week 8 narrative metrics verified:", p)

if __name__ == "__main__":
    main()
