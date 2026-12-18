-- Q10. Cancellation rate with a 3-month moving average
-- Business question: Is order cancellation getting worse, or is it monthly noise?
-- Techniques: window frame ROWS BETWEEN 2 PRECEDING AND CURRENT ROW, ratio of window sums
WITH monthly AS (
    SELECT  strftime('%Y-%m', order_date)                      AS order_month,
            COUNT(*)                                           AS orders,
            SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled
    FROM    orders
    GROUP BY strftime('%Y-%m', order_date)
)
SELECT  order_month,
        orders,
        cancelled,
        ROUND(100.0 * cancelled / orders, 1) AS cancel_rate_pct,
        ROUND(100.0 * SUM(cancelled) OVER (ORDER BY order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
                    / SUM(orders)    OVER (ORDER BY order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS cancel_rate_3m_avg_pct
FROM    monthly
ORDER BY order_month;
