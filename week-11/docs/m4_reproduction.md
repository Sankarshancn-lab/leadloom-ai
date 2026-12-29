# Week 11 — Client review and reproduction

Open `../reports/client_review.html` first. The linked criteria table and gap
register provide the narrative entry point; the consolidated notebook is the
actual-kernel reproducible analysis. The three highest-priority review gaps
and their remaining actions are explicit.

From the original LeadLoom AI repository and existing Python 3.11 environment:

```cmd
python -m unittest discover -s week-11\tests -v
python week-11\scripts\run_week11_m4.py
```

M4 requires M3 PASS, unchanged original evidence, the active environment's
existing notebook dependencies, and the original local source datasets and
model. It re-verifies the integrated evidence in a real kernel. No model
retraining or test-set threshold selection is performed.

The review archive contains aggregate evidence and review materials only.
Raw CSVs, SQLite, frozen model and the row-level CRM CSV are local-only. The
reviewer may verify the existence and hash of the CRM export from aggregate
evidence; provide the row-level file only through an authorized private
submission channel if required. The archive is not a standalone data bundle.

Actual peer feedback, mentor review, browser walkthrough and portal upload
are not automatically performed. The status JSON outside the archive records
the verified ZIP size and SHA-256.
