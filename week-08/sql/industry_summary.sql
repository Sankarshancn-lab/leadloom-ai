SELECT industry, COUNT(*) AS leads, AVG(lead_score) AS mean_score,
       SUM(CASE WHEN priority = 'High' THEN 1 ELSE 0 END) AS high_priority
FROM scored_leads GROUP BY industry ORDER BY industry;
