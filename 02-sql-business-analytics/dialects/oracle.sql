-- ============================================================================
-- Oracle SQL version of the schema + three flagship queries (Oracle 12c+).
-- STATUS: hand-translated from the SQLite originals in ../sql. The SQLite
-- versions are the ones executed and cross-checked in this repo; run this file
-- in SQL Developer / SQL*Plus and compare against ../results/*.csv.
--
-- Load data: SQL Developer -> right-click table -> Import Data (CSV, date format YYYY-MM-DD),
-- or SQL*Loader with the CSVs in ../data/.
-- ============================================================================

CREATE TABLE customers (
    customer_id         NUMBER(10)    PRIMARY KEY,
    full_name           VARCHAR2(100) NOT NULL,
    city                VARCHAR2(50)  NOT NULL,
    segment             VARCHAR2(20)  NOT NULL CHECK (segment IN ('Consumer', 'Small Business', 'Corporate')),
    acquisition_channel VARCHAR2(30)  NOT NULL,
    signup_date         DATE          NOT NULL
);

CREATE TABLE products (
    product_id   NUMBER(10)    PRIMARY KEY,
    product_name VARCHAR2(100) NOT NULL UNIQUE,
    category     VARCHAR2(50)  NOT NULL,
    unit_price   NUMBER(10, 2) NOT NULL CHECK (unit_price > 0),
    unit_cost    NUMBER(10, 2) NOT NULL CHECK (unit_cost > 0)
);

CREATE TABLE orders (
    order_id    NUMBER(10)   PRIMARY KEY,
    customer_id NUMBER(10)   NOT NULL REFERENCES customers (customer_id),
    order_date  DATE         NOT NULL,
    status      VARCHAR2(15) NOT NULL CHECK (status IN ('Completed', 'Cancelled', 'Returned')),
    channel     VARCHAR2(20) NOT NULL
);

CREATE TABLE order_items (
    order_item_id NUMBER(10)   PRIMARY KEY,
    order_id      NUMBER(10)   NOT NULL REFERENCES orders (order_id),
    product_id    NUMBER(10)   NOT NULL REFERENCES products (product_id),
    quantity      NUMBER(5)    NOT NULL CHECK (quantity > 0),
    discount_pct  NUMBER(4, 3) DEFAULT 0 NOT NULL CHECK (discount_pct BETWEEN 0 AND 0.5)
);

CREATE INDEX idx_orders_customer ON orders (customer_id);
CREATE INDEX idx_orders_date     ON orders (order_date);
CREATE INDEX idx_items_order     ON order_items (order_id);
CREATE INDEX idx_items_product   ON order_items (product_id);

CREATE OR REPLACE VIEW v_order_lines AS
SELECT  oi.order_item_id, o.order_id, o.customer_id, o.order_date, o.status, o.channel,
        p.product_id, p.product_name, p.category, oi.quantity, oi.discount_pct,
        oi.quantity * p.unit_price * (1 - oi.discount_pct) AS revenue,
        oi.quantity * p.unit_cost                          AS cost
FROM    order_items oi
JOIN    orders   o ON o.order_id   = oi.order_id
JOIN    products p ON p.product_id = oi.product_id;

-- ---------------------------------------------------------------------------
-- Q1  Monthly revenue, MoM growth, running total
--     Changes vs SQLite: TRUNC(date,'MM') + TO_CHAR instead of strftime
-- ---------------------------------------------------------------------------
WITH monthly AS (
    SELECT  TRUNC(order_date, 'MM')   AS order_month,
            COUNT(DISTINCT order_id)  AS orders,
            ROUND(SUM(revenue), 2)    AS revenue
    FROM    v_order_lines
    WHERE   status = 'Completed'
    GROUP BY TRUNC(order_date, 'MM')
)
SELECT  TO_CHAR(order_month, 'YYYY-MM') AS month_label,
        orders,
        revenue,
        ROUND(100 * (revenue - LAG(revenue) OVER (ORDER BY order_month))
                  / LAG(revenue) OVER (ORDER BY order_month), 1) AS mom_growth_pct,
        ROUND(SUM(revenue) OVER (ORDER BY order_month), 2)       AS cumulative_revenue
FROM    monthly
ORDER BY order_month;

-- ---------------------------------------------------------------------------
-- Q7  Average days between orders by segment
--     Changes vs SQLite: DATE - DATE returns days directly (no julianday);
--     Oracle does not allow AS before a table alias.
-- ---------------------------------------------------------------------------
WITH ordered AS (
    SELECT  o.customer_id, c.segment, o.order_date,
            LAG(o.order_date) OVER (PARTITION BY o.customer_id ORDER BY o.order_date, o.order_id) AS previous_order_date
    FROM    orders o
    JOIN    customers c ON c.customer_id = o.customer_id
    WHERE   o.status = 'Completed'
)
SELECT  segment,
        COUNT(previous_order_date)                          AS repeat_orders,
        ROUND(AVG(order_date - previous_order_date), 1)     AS avg_days_between_orders
FROM    ordered
WHERE   previous_order_date IS NOT NULL
GROUP BY segment
ORDER BY avg_days_between_orders;

-- ---------------------------------------------------------------------------
-- Q11  Win-back list
--      Changes vs SQLite: FETCH FIRST n ROWS ONLY instead of LIMIT; date subtraction instead of julianday
-- ---------------------------------------------------------------------------
SELECT  *
FROM (
    SELECT  c.customer_id,
            c.full_name,
            c.segment,
            s.orders,
            s.last_order_date,
            TRUNC((SELECT MAX(order_date) FROM orders) - s.last_order_date) AS days_since_last_order,
            ROUND(s.revenue, 2)                                              AS lifetime_revenue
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
FETCH FIRST 15 ROWS ONLY;
