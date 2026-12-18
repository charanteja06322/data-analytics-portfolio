-- Q7. Average days between consecutive orders, by customer segment
-- Business question: How often do different segments reorder (to time win-back emails)?
-- Techniques: LAG() partitioned by customer, date arithmetic
WITH ordered AS (
    SELECT  o.customer_id,
            c.segment,
            o.order_date,
            LAG(o.order_date) OVER (PARTITION BY o.customer_id ORDER BY o.order_date, o.order_id) AS previous_order_date
    FROM    orders o
    JOIN    customers c ON c.customer_id = o.customer_id
    WHERE   o.status = 'Completed'
)
SELECT  segment,
        COUNT(previous_order_date)                                                AS repeat_orders,
        ROUND(AVG(julianday(order_date) - julianday(previous_order_date)), 1)     AS avg_days_between_orders
FROM    ordered
WHERE   previous_order_date IS NOT NULL
GROUP BY segment
ORDER BY avg_days_between_orders;
