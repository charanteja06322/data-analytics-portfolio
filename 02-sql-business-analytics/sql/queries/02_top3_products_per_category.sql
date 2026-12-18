-- Q2. Top 3 products in every category
-- Business question: Which products carry each category, and how concentrated is it?
-- Techniques: ROW_NUMBER() OVER (PARTITION BY ...), share-of-total with a window SUM
WITH product_totals AS (
    SELECT  category, product_name,
            SUM(revenue)         AS revenue,
            SUM(revenue - cost)  AS profit
    FROM    v_order_lines
    WHERE   status = 'Completed'
    GROUP BY category, product_name
),
ranked AS (
    SELECT  pt.*,
            ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC) AS rank_in_category,
            revenue / SUM(revenue) OVER (PARTITION BY category)              AS share_of_category
    FROM    product_totals pt
)
SELECT  category,
        rank_in_category,
        product_name,
        ROUND(revenue, 2)               AS revenue,
        ROUND(profit, 2)                AS profit,
        ROUND(100 * share_of_category, 1) AS pct_of_category_revenue
FROM    ranked
WHERE   rank_in_category <= 3
ORDER BY category, rank_in_category;
