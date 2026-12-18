-- Q9. Do discounts pay for themselves?
-- Business question: What happens to units, revenue and margin as discount depth increases?
-- Techniques: CASE bucketing, per-line vs per-order metrics
SELECT  CASE WHEN discount_pct = 0    THEN '1. No discount'
             WHEN discount_pct <= 0.10 THEN '2. 5-10%'
             ELSE                          '3. 15-20%' END       AS discount_band,
        COUNT(*)                                                 AS order_lines,
        ROUND(AVG(quantity), 2)                                  AS avg_units_per_line,
        ROUND(SUM(revenue), 2)                                   AS revenue,
        ROUND(100.0 * SUM(revenue - cost) / SUM(revenue), 1)     AS margin_pct,
        ROUND(SUM(revenue - cost) / COUNT(*), 2)                 AS profit_per_line
FROM    v_order_lines
WHERE   status = 'Completed'
GROUP BY 1
ORDER BY 1;
