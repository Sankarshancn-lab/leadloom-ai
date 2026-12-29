"""Execute M1 from the repository; write aggregate evidence only."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for source in ("week-04/src", "week-07/src", "week-10/src"):
    sys.path.insert(0, str(ROOT / source))


def main() -> int:
    output = ROOT / "week-10" / "reports" / "frozen_model_validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        from leadloom_fpr.audit import run_validation

        result = run_validation(ROOT)
    except Exception as exc:
        result = {"status": "FAIL", "reason": f"{type(exc).__name__}: {exc}"}

    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(output)
    print(f"Week 10 M1: {result['status']}")
    if "historical_test" in result:
        t = result["historical_test"]
        print(f"Historical test rows: {t['records']}")
        print(f"TN={t['tn']} FP={t['fp']} FN={t['fn']} TP={t['tp']}")
        print(f"FPR at score 60: {t['fpr']:.6%} (strict limit: <25%)")
        print(f"ROC-AUC: {t['roc_auc']:.9f}")
        print(f"Precision: {t['precision']:.6%} | Recall: {t['recall']:.6%}")
        print(f"Specificity: {t['specificity']:.6%} | FNR: {t['fnr']:.6%}")
        print(f"Unlabelled new leads: {result['new_leads_predicted_only']['records']}")
        print(f"Priority counts: {result['new_leads_predicted_only']['priority_counts']}")
        print("Reference metrics, input hashes and CRM export reconciled.")
    else:
        print(result.get("reason", "Validation failed; inspect evidence."))
    print(f"Evidence: {output.relative_to(ROOT)}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
