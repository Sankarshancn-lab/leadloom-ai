"""Run Week 2 from any working directory using Python 3.11+."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from leadloom_eda.analysis import analyze  # noqa: E402
from leadloom_eda.reporting import write_report  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT.parent / "data" / "raw")
    parser.add_argument("--output", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    result = analyze(args.data_dir)
    write_report(result, args.output)
    print(f"PASS — {result['historical']['records']} historical leads; {result['new']['records']} new leads")
    print(f"Report: {args.output / 'week_02_eda_report.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
