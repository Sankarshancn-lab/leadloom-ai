-- Outcome-linked patterns from training only.
SELECT industry, COUNT(*) AS leads, SUM(converted) AS converted,
       AVG(1.0 * converted) AS conversion_rate
FROM training_leads GROUP BY industry ORDER BY industry;
