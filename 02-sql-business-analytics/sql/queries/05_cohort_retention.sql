-- Q5. Monthly cohort retention (first 6 months), cohorts from 2023-01 to 2024-06
-- Business question: Of the customers who first bought in month X, how many buy again N months later?
-- Techniques: chained CTEs, self-derived cohort key, month-offset arithmetic, COUNT(DISTINCT)
WITH activity AS (                                    -- one row per customer per active month
    SELECT DISTINCT customer_id, strftime('%Y-%m', order_date) AS order_month
    FROM   orders
    WHERE  status = 'Completed'
),
first_order AS (
    SELECT customer_id, MIN(order_month) AS cohort_month
    FROM   activity
    GROUP BY customer_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM   first_order
    GROUP BY cohort_month
),
offsets AS (
    SELECT  f.cohort_month,
            a.customer_id,
            (CAST(substr(a.order_month, 1, 4) AS INTEGER) - CAST(substr(f.cohort_month, 1, 4) AS INTEGER)) * 12
          + (CAST(substr(a.order_month, 6, 2) AS INTEGER) - CAST(substr(f.cohort_month, 6, 2) AS INTEGER)) AS month_offset
    FROM    activity a
    JOIN    first_order f ON f.customer_id = a.customer_id
)
SELECT  o.cohort_month,
        s.cohort_size,
        o.month_offset,
        COUNT(DISTINCT o.customer_id)                                         AS active_customers,
        ROUND(100.0 * COUNT(DISTINCT o.customer_id) / s.cohort_size, 1)       AS retention_pct
FROM    offsets o
JOIN    cohort_size s ON s.cohort_month = o.cohort_month
WHERE   o.month_offset BETWEEN 0 AND 6
  AND   o.cohort_month BETWEEN '2023-01' AND '2024-06'
GROUP BY o.cohort_month, s.cohort_size, o.month_offset
ORDER BY o.cohort_month, o.month_offset;
