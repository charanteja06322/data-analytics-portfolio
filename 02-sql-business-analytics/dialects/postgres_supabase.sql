-- ============================================================================
-- Postgres / Supabase version of the schema + three flagship queries.
-- STATUS: hand-translated from the SQLite originals in ../sql. The SQLite
-- versions are the ones executed and cross-checked in this repo; run this file
-- in the Supabase SQL editor and compare against ../results/*.csv.
--
-- Load data: Table Editor -> Import data from CSV (files in ../data/), or in psql:
--   \copy public.customers   from 'data/customers.csv'   csv header
--   \copy public.products    from 'data/products.csv'    csv header
--   \copy public.orders      from 'data/orders.csv'      csv header
--   \copy public.order_items from 'data/order_items.csv' csv header
-- ============================================================================

create table if not exists public.customers (
    customer_id         integer primary key,
    full_name           text not null,
    city                text not null,
    segment             text not null check (segment in ('Consumer', 'Small Business', 'Corporate')),
    acquisition_channel text not null,
    signup_date         date not null
);

create table if not exists public.products (
    product_id   integer primary key,
    product_name text not null unique,
    category     text not null,
    unit_price   numeric(10, 2) not null check (unit_price > 0),
    unit_cost    numeric(10, 2) not null check (unit_cost > 0)
);

create table if not exists public.orders (
    order_id    integer primary key,
    customer_id integer not null references public.customers (customer_id),
    order_date  date not null,
    status      text not null check (status in ('Completed', 'Cancelled', 'Returned')),
    channel     text not null
);

create table if not exists public.order_items (
    order_item_id integer primary key,
    order_id      integer not null references public.orders (order_id),
    product_id    integer not null references public.products (product_id),
    quantity      integer not null check (quantity > 0),
    discount_pct  numeric(4, 3) not null default 0 check (discount_pct between 0 and 0.5)
);

create index if not exists idx_orders_customer on public.orders (customer_id);
create index if not exists idx_orders_date     on public.orders (order_date);
create index if not exists idx_items_order     on public.order_items (order_id);
create index if not exists idx_items_product   on public.order_items (product_id);

-- Supabase exposes public tables through its API, so turn Row Level Security on.
-- With no policies, only the service role / SQL editor can read these tables.
alter table public.customers   enable row level security;
alter table public.products    enable row level security;
alter table public.orders      enable row level security;
alter table public.order_items enable row level security;

-- security_invoker makes the view respect the caller's RLS instead of the owner's.
create or replace view public.v_order_lines with (security_invoker = true) as
select  oi.order_item_id, o.order_id, o.customer_id, o.order_date, o.status, o.channel,
        p.product_id, p.product_name, p.category, oi.quantity, oi.discount_pct,
        oi.quantity * p.unit_price * (1 - oi.discount_pct) as revenue,
        oi.quantity * p.unit_cost                          as cost
from    public.order_items oi
join    public.orders   o on o.order_id   = oi.order_id
join    public.products p on p.product_id = oi.product_id;

-- ---------------------------------------------------------------------------
-- Q1  Monthly revenue, MoM growth, running total
--     Changes vs SQLite: date_trunc() instead of strftime()
-- ---------------------------------------------------------------------------
with monthly as (
    select  date_trunc('month', order_date)::date as order_month,
            count(distinct order_id)              as orders,
            round(sum(revenue), 2)                as revenue
    from    v_order_lines
    where   status = 'Completed'
    group by 1
)
select  to_char(order_month, 'YYYY-MM') as order_month,
        orders,
        revenue,
        round(100.0 * (revenue - lag(revenue) over (order by order_month))
                    / lag(revenue) over (order by order_month), 1) as mom_growth_pct,
        round(sum(revenue) over (order by order_month), 2)         as cumulative_revenue
from    monthly
order by monthly.order_month;

-- ---------------------------------------------------------------------------
-- Q5  Cohort retention
--     Changes vs SQLite: real DATE columns, extract() for the month offset
-- ---------------------------------------------------------------------------
with activity as (
    select distinct customer_id, date_trunc('month', order_date)::date as order_month
    from   orders
    where  status = 'Completed'
),
first_order as (
    select customer_id, min(order_month) as cohort_month from activity group by customer_id
),
cohort_size as (
    select cohort_month, count(*) as cohort_size from first_order group by cohort_month
),
offsets as (
    select  f.cohort_month,
            a.customer_id,
            (extract(year  from a.order_month) - extract(year  from f.cohort_month)) * 12
          + (extract(month from a.order_month) - extract(month from f.cohort_month)) as month_offset
    from    activity a
    join    first_order f on f.customer_id = a.customer_id
)
select  to_char(o.cohort_month, 'YYYY-MM')                              as cohort_month,
        s.cohort_size,
        o.month_offset,
        count(distinct o.customer_id)                                   as active_customers,
        round(100.0 * count(distinct o.customer_id) / s.cohort_size, 1) as retention_pct
from    offsets o
join    cohort_size s on s.cohort_month = o.cohort_month
where   o.month_offset between 0 and 6
  and   o.cohort_month between date '2023-01-01' and date '2024-06-01'
group by o.cohort_month, s.cohort_size, o.month_offset
order by o.cohort_month, o.month_offset;

-- ---------------------------------------------------------------------------
-- Q7  Average days between orders by segment
--     Changes vs SQLite: date - date already returns whole days (no julianday)
-- ---------------------------------------------------------------------------
with ordered as (
    select  o.customer_id, c.segment, o.order_date,
            lag(o.order_date) over (partition by o.customer_id order by o.order_date, o.order_id) as previous_order_date
    from    orders o
    join    customers c on c.customer_id = o.customer_id
    where   o.status = 'Completed'
)
select  segment,
        count(previous_order_date)                                  as repeat_orders,
        round(avg(order_date - previous_order_date), 1)             as avg_days_between_orders
from    ordered
where   previous_order_date is not null
group by segment
order by avg_days_between_orders;
