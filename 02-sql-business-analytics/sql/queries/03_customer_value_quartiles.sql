-- Q3. Customer value quartiles
-- Business question: How much of revenue comes from our best customers?
-- Techniques: NTILE(), subquery for grand total, multi-level aggregation
WITH customer_revenue AS (
    SELECT  customer_id,
            COUNT(DISTINCT order_id) AS orders,
            SUM(revenue)             AS revenue
    FROM    v_order_lines
    WHERE   status = 'Completed'
    GROUP BY customer_id
),
tiered AS (
    SELECT  customer_revenue.*,
            NTILE(4) OVER (ORDER BY revenue DESC) AS value_quartile   -- 1 = top 25% of customers
    FROM    customer_revenue
)
SELECT  value_quartile,
        COUNT(*)                                                         AS customers,
        ROUND(SUM(revenue), 2)                                           AS revenue,
        ROUND(100.0 * SUM(revenue) / (SELECT SUM(revenue) FROM customer_revenue), 1) AS pct_of_revenue,
        ROUND(AVG(revenue), 2)                                           AS avg_lifetime_value,
        ROUND(AVG(orders), 2)                                            AS avg_orders
FROM    tiered
GROUP BY value_quartile
ORDER BY value_quartile;
