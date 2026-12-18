-- Q1. Monthly revenue, month-over-month growth and running total
-- Business question: Is the business growing, and how fast?
-- Techniques: CTE, aggregation, LAG(), cumulative SUM() OVER
WITH monthly AS (
    SELECT  strftime('%Y-%m', order_date)  AS order_month,
            COUNT(DISTINCT order_id)       AS orders,
            ROUND(SUM(revenue), 2)         AS revenue
    FROM    v_order_lines
    WHERE   status = 'Completed'
    GROUP BY strftime('%Y-%m', order_date)
)
SELECT  order_month,
        orders,
        revenue,
        ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY order_month))
                    / LAG(revenue) OVER (ORDER BY order_month), 1) AS mom_growth_pct,
        ROUND(SUM(revenue) OVER (ORDER BY order_month), 2)         AS cumulative_revenue
FROM    monthly
ORDER BY order_month;
