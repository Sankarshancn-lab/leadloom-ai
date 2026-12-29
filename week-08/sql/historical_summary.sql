-- Observed historical results; not a prediction.
SELECT COUNT(*) AS leads, SUM(converted) AS converted,
       AVG(1.0 * converted) AS conversion_rate
FROM historical_leads;
