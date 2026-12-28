# Week 6 — Deep-dive analysis — refine and validate feature importance

## Methodology
Recompute two training-period RFQ conversion observations independently from raw CSV and SQL, verify model logit reconstruction and coefficient/importance consistency, and analyze validation industry segments and a static-only sensitivity model. Do not use the test set to refine the frozen model.

## Evidence and business implications
All 7/7 feature-importance checks are met. The static-only model drops validation AUC by 0.1908; confirm response time, RFQ count and website visits are available strictly before the scoring decision. If not, the full model is not deployment-ready. The sensitivity model is not a replacement for the accepted frozen model.

Evidence: reports/deep_dive.json, notebook, test log. Confirm local execution before submission.
