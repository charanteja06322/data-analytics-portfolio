-- Q6. Pareto / ABC classification of products
-- Business question: Which few products drive most revenue (class A), and which are the long tail (class C)?
-- Techniques: running total with an explicit window frame, CASE classification
WITH product_revenue AS (
    SELECT  product_name, category, SUM(revenue) AS revenue
    FROM    v_order_lines
    WHERE   status = 'Completed'
    GROUP BY product_name, category
),
cumulative AS (
    SELECT  product_name, category, revenue,
            SUM(revenue) OVER (ORDER BY revenue DESC, product_name
                               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_revenue,
            SUM(revenue) OVER ()                                                   AS total_revenue
    FROM    product_revenue
)
SELECT  product_name,
        category,
        ROUND(revenue, 2)                                  AS revenue,
        ROUND(100.0 * running_revenue / total_revenue, 1)  AS cumulative_pct,
        CASE WHEN (running_revenue - revenue) / total_revenue < 0.80 THEN 'A'   -- starts inside the first 80%
             WHEN (running_revenue - revenue) / total_revenue < 0.95 THEN 'B'
             ELSE 'C' END                                  AS abc_class
FROM    cumulative
ORDER BY revenue DESC, product_name;
