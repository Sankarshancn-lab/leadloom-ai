-- Business KPI; full history, descriptive only.
SELECT COUNT(*) AS leads,
       SUM(converted) AS converted,
       COUNT(*) - SUM(converted) AS not_converted,
       AVG(1.0 * converted) AS conversion_rate,
       AVG(response_time_hours) AS mean_response_hours,
       AVG(rfq_count) AS mean_rfqs,
       AVG(website_visits) AS mean_visits
FROM historical_leads;
