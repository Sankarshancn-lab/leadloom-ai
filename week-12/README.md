# Week 12 — Final dashboard and strategic brief

## M5 dashboard

Execute from the original LeadLoom AI repository and its Python 3.11 environment.

```cmd
python week-12\scripts\run_week12_m5.py
start "" "week-12\dashboard\index.html"
```

The final dashboard is a self-contained, offline aggregate-only HTML application.
It derives all filter cohorts from the previously reconciled CRM export locally,
verifies the original ROC curve, and keeps historical model quality separate
from predicted new-lead scores. No original artifacts are rewritten.

Filters: segment by industry, company size or enquiry type, select the
segment and priority, or click a comparison row. Reset restores all scored
leads. Export view CSV downloads aggregate summary data only. Small-group
means below 10 records are suppressed. The fixed historical model metrics
never change under new-lead filters.

M5 requires Node (for JavaScript unit tests and native CDP browser checks)
and an installed Edge or Chrome browser. Browser QA uses an isolated temporary
profile on localhost; it does not access the user's signed-in profile. All
filter combinations, drill-down, reset, aggregate download, canvas rendering,
responsive viewport overflow and console errors are checked. Desktop/mobile
screenshots and the browser status are in `reports/`.

The dashboard has not been publicly deployed; it is published as a local
self-contained HTML artifact. Real peer/mentor feedback and operational
deployment validation remain pending. M6 creates the strategic brief,
presentation and reflection; M7 packages and tests the final deliverables.
