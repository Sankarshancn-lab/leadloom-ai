# LeadLoom AI — Week 02: Data Exploration & Brief Analysis

Cynaris Solutions | IndiaMART B2B | Sankarshan C N

## Deliverables
- `reports/week_02_eda_report.html`: self-contained structured report; open in
  any browser (no internet required). Descriptive charts and 5 observations
  with hypotheses included.
- `reports/column_profile.csv`: dataset dimensions via JSON, column types,
  null counts, and cardinality.
- `reports/numeric_summary.csv`, `feature_distributions.csv`,
  `monthly_volume.csv`, and `development_conversion.csv`: analysis evidence.
- `reports/eda_profile.json`: all source profiles and results, including
  hashes, dimensions, target counts and distributions.
- `src/leadloom_eda/`: modular analysis and reporting code.
- `scripts/run_week02.py`: command-line entry point.
- `tests/test_eda.py`: automated unit and evidence checks.

## Windows CMD runbook
Extract the archive to the existing independent project directory
C:\Users\Asus\leadloom-ai. It adds only week-02. Keep week-01 unchanged.
Use the existing LeadLoom AI Python 3.11.9 virtual environment and six
source files already stored in data\raw. No installs required.

    cd /d C:\Users\Asus\leadloom-ai
    .venv\Scripts\activate.bat
    cd week-02
    python scripts\run_week02.py
    python -m unittest discover -s tests -v
    python -m pip check
    start "" "reports\week_02_eda_report.html"

The script reads raw data without modifying it and regenerates reports
in week-02/reports. Tests run after generation and verify reconciliation
and input validation. The initial evidence was generated on the available
Python 3.12 workspace, not on the user's Windows system.

## Quality and scope
Use standard-library Python to avoid unnecessary dependencies. No model
training or full acceptance test in Week 2. The report identifies its 5
outcome-linked hypotheses using only Dec 2025–Jul 2026 development rows.
All rows are profiled for source quality and univariate distributions.
The exact future portal task cards have not yet been provided; the deliverables
cover the visible Week 2 milestone description. No Git commit or submission
is represented as completed. The final logistic regression and notebook
will use suitable ML tooling in later weeks.
