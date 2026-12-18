-- Q11. High-value customers who have gone quiet (win-back list)
-- Business question: Which repeat customers should the retention team contact first?
-- Techniques: scalar subquery for "as-of" date, derived table to filter on a computed column, LIMIT
SELECT  *
FROM (
    SELECT  c.customer_id,
            c.full_name,
            c.segment,
            s.orders,
            s.last_order_date,
            CAST(julianday((SELECT MAX(order_date) FROM orders)) - julianday(s.last_order_date) AS INTEGER) AS days_since_last_order,
            ROUND(s.revenue, 2) AS lifetime_revenue
    FROM (
        SELECT  customer_id,
                COUNT(DISTINCT order_id) AS orders,
                MAX(order_date)          AS last_order_date,
                SUM(revenue)             AS revenue
        FROM    v_order_lines
        WHERE   status = 'Completed'
        GROUP BY customer_id
    ) s
    JOIN customers c ON c.customer_id = s.customer_id
) t
WHERE   orders >= 3
  AND   days_since_last_order > 120
ORDER BY lifetime_revenue DESC
LIMIT 15;
