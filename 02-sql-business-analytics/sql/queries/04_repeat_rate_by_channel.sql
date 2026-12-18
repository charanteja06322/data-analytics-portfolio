-- Q4. Repeat-purchase rate by acquisition channel
-- Business question: Which marketing channels bring customers who come back?
-- Techniques: JOIN with filter in ON clause, conditional aggregation (CASE inside SUM)
WITH customer_orders AS (
    SELECT  c.customer_id,
            c.acquisition_channel,
            COUNT(o.order_id) AS orders
    FROM    customers c
    JOIN    orders o ON o.customer_id = c.customer_id AND o.status = 'Completed'
    GROUP BY c.customer_id, c.acquisition_channel
)
SELECT  acquisition_channel,
        COUNT(*)                                             AS buyers,
        SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END)         AS repeat_buyers,
        ROUND(100.0 * SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_rate_pct,
        ROUND(AVG(orders), 2)                                AS avg_orders_per_buyer
FROM    customer_orders
GROUP BY acquisition_channel
ORDER BY repeat_rate_pct DESC;
