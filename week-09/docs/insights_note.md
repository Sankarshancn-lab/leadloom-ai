# Week 9 — Final business narrative and dashboard validation

## Findings and recommended actions
- **Prioritize 1,111 of 5,000 leads (22.2%) for review**: a high score is not a guarantee of conversion. Use medium and low queues for capacity-based follow-up, not automatic rejection.
- The model uses fixed logistic regression with one-hot encoding and training-only standardization. The chronological training, validation and test cohorts contain 7,960, 2,022 and 2,018 leads respectively. The frozen test ROC-AUC is 0.7972 and false-positive rate is 8.85% at score 60; recall is only 43.61%. Do not optimize on the held-out test or claim that AUC is accuracy.
- RFQ count contributes most to validation ranking; response time and enquiry type also matter. Importance and coefficients are associations, not causal proof.
- No missing values or duplicate IDs in the new batch. IQR flags are not evidence of erroneous values; retain valid extremes. No imputation or deletion was needed.
- The P207 data is synthetic. Actual new-lead conversion is unknown; historical conversion is not the predicted batch conversion rate. Confirm feature availability before the scoring event and monitor calibration, conversion and sales capacity after deployment.
