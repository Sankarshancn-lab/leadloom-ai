# Operational readiness — limitations and verification plan

The project datasets are synthetic. All metrics describe historical synthetic
labels or model predictions; no live conversion or commercial result has
been measured. Acceptance criteria are verified on the supplied project data,
not as a certification of live performance.

## Scoring contract

- Decision point: precisely define when a seller receives a lead score.
- `response_time_hours`: establish when response time is known; it must not
  incorporate actions occurring after the score is generated.
- `rfq_count`: use a nonnegative integer count observed as of the decision
  time. The raw data dictionary calls this field text; the verified original
  pipeline validates and casts it to integer. Document this convention
  without rewriting the source dataset.
- `website_visits`: use only visits observed before scoring.
- Industry, company size and enquiry type: confirm their values are available,
  quality-checked and appropriately governed at scoring time.

## Pilot and monitoring

1. Confirm event timestamps, outcome definitions, data ownership and seller
   capacity before authorizing a pilot.
2. Apply the fixed required score threshold of 60 and retain a follow-up
   pathway below it. The score 40 boundary is a proposed nurture policy.
3. Collect delayed real conversion outcomes with a defined observation window.
4. Monitor labelled FPR, recall, precision, calibration and drift; compare
   results by relevant cohorts with sufficient labelled sample sizes.
5. Review risks, cost of missed opportunities and workload with stakeholders
   before changing any threshold or model. Use an appropriate validation
   cohort, not the original held-out test set, for decisions.

## Outstanding dependency

The project does not include actual event-time data or real operational
outcomes. The readiness plan is documented, but feature timing, live model
generalization, commercial impact and production deployment remain unverified.
