-- Q8. Sales-channel profitability
-- Business question: Which sales channel earns the most per order, and at what margin?
-- Techniques: GROUP BY with HAVING, ratio metrics, derived AOV
SELECT  channel,
        COUNT(DISTINCT order_id)                           AS orders,
        ROUND(SUM(revenue), 2)                             AS revenue,
        ROUND(SUM(revenue - cost), 2)                      AS profit,
        ROUND(100.0 * SUM(revenue - cost) / SUM(revenue), 1) AS margin_pct,
        ROUND(SUM(revenue) / COUNT(DISTINCT order_id), 2)  AS avg_order_value
FROM    v_order_lines
WHERE   status = 'Completed'
GROUP BY channel
HAVING  COUNT(DISTINCT order_id) > 100
ORDER BY profit DESC;
