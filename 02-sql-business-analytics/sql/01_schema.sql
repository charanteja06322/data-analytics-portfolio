-- Schema for the e-commerce analytics database (SQLite dialect, ANSI-style types).
-- Postgres/Supabase and Oracle versions live in ../dialects/.

DROP VIEW  IF EXISTS v_order_lines;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id         INTEGER PRIMARY KEY,
    full_name           TEXT    NOT NULL,
    city                TEXT    NOT NULL,
    segment             TEXT    NOT NULL CHECK (segment IN ('Consumer', 'Small Business', 'Corporate')),
    acquisition_channel TEXT    NOT NULL,
    signup_date         TEXT    NOT NULL            -- ISO 'YYYY-MM-DD'
);

CREATE TABLE products (
    product_id   INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL UNIQUE,
    category     TEXT NOT NULL,
    unit_price   REAL NOT NULL CHECK (unit_price > 0),
    unit_cost    REAL NOT NULL CHECK (unit_cost > 0)
);

CREATE TABLE orders (
    order_id    INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (customer_id),
    order_date  TEXT    NOT NULL,
    status      TEXT    NOT NULL CHECK (status IN ('Completed', 'Cancelled', 'Returned')),
    channel     TEXT    NOT NULL                    -- Web / Mobile App / Marketplace
);

CREATE TABLE order_items (
    order_item_id INTEGER PRIMARY KEY,
    order_id      INTEGER NOT NULL REFERENCES orders (order_id),
    product_id    INTEGER NOT NULL REFERENCES products (product_id),
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    discount_pct  REAL    NOT NULL DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 0.5)
);

CREATE INDEX idx_orders_customer ON orders (customer_id);
CREATE INDEX idx_orders_date     ON orders (order_date);
CREATE INDEX idx_items_order     ON order_items (order_id);
CREATE INDEX idx_items_product   ON order_items (product_id);

-- One row per order line with revenue and cost already worked out, so every
-- analysis uses the same definition of "revenue".
CREATE VIEW v_order_lines AS
SELECT  oi.order_item_id,
        o.order_id,
        o.customer_id,
        o.order_date,
        o.status,
        o.channel,
        p.product_id,
        p.product_name,
        p.category,
        oi.quantity,
        oi.discount_pct,
        oi.quantity * p.unit_price * (1 - oi.discount_pct) AS revenue,
        oi.quantity * p.unit_cost                          AS cost
FROM    order_items oi
JOIN    orders   o ON o.order_id   = oi.order_id
JOIN    products p ON p.product_id = oi.product_id;
