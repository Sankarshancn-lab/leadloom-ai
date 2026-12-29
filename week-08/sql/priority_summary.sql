-- New lead priority: predictions only, distinct from historical outcomes.
SELECT priority, COUNT(*) AS leads, AVG(lead_score) AS mean_score
FROM scored_leads GROUP BY priority ORDER BY
    CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;
