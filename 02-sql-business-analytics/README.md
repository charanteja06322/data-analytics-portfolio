# 02 - SQL analytics on an e-commerce database

SQL (CTEs, window functions, joins, a view), run on SQLite. Oracle and Postgres/Supabase versions are in `dialects/`.

Four tables (`customers`, `products`, `orders`, `order_items`) and a view, `v_order_lines`, that works out revenue and cost per order
line once so every query uses the same definition: `quantity * unit_price * (1 - discount_pct)`, completed orders only.
There are 11 queries in `sql/queries/`, each opening with the question it answers. `results/RESULTS.md` shows every query next to its output.

## Data
Synthetic: 1,500 customers, 3,350 orders and 6,735 order lines over 2023-2024, built by `build_database.py` with a fixed seed.
I set the generator so that customers from Email and Referral come back more often than those from Paid Ads and Social, which gives
the retention queries something to find.

## Queries

| # | Question | Main techniques |
|---|---|---|
| 01 | How fast is monthly revenue growing? | `LAG()`, running `SUM() OVER` |
| 02 | Top 3 products in each category | `ROW_NUMBER() OVER (PARTITION BY ...)` |
| 03 | How much revenue comes from the best customers? | `NTILE(4)` |
| 04 | Which acquisition channels give repeat buyers? | `CASE` inside `SUM` |
| 05 | Cohort retention for the first 6 months | chained CTEs, month offsets |
| 06 | Pareto / ABC classes for products | running total with a window frame |
| 07 | Days between orders by customer segment | `LAG()` over a partition |
| 08 | Profit and margin by sales channel | `GROUP BY ... HAVING` |
| 09 | Do discounts pay for themselves? | `CASE` buckets |
| 10 | Cancellation rate, 3-month moving average | `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` |
| 11 | Valuable customers who stopped ordering | derived table, scalar subquery |

## What came out
- The top 25% of customers bring in 56% of revenue. The bottom 25% bring 4.9% (Q3).
- Repeat-purchase rate: Email 63.6%, Referral 63.4%, Organic Search 56.6%, Paid Ads 43.5%, Social 43.4% (Q4).
- On average 20.2% of a cohort orders again the month after its first order, and 7.5% by month six (Q5).
- Margin is 49.5% with no discount and 39.4% at 15-20% off. Units per line stay at about 2.0 either way (Q9).
- The 3-month average cancellation rate ends at 5.9% (Q10).

December 2024 shows revenue down 29.8% on November in Q1. Part of that is an edge effect: people who signed up late in December
haven't placed their first order yet. It shouldn't be read as a trend.

## Checks
I ran every query through Python and through the `sqlite3` command line, and compared total revenue, month-over-month growth,
the top-quartile share, repeat rates and one cohort cell with separate pandas calculations. They match.

The Postgres/Supabase and Oracle files (`dialects/postgres_supabase.sql`, `dialects/oracle.sql`) hold the schema and three queries each, translated by hand.
I have not run them on either database. `dialects/README.md` lists the syntax differences, such as `TRUNC(date,'MM')` in Oracle against
`date_trunc` in Postgres, and `FETCH FIRST` against `LIMIT`. To check them, load the CSVs from `data/` and compare with `results/`.

## Run
```bash
pip install -r ../requirements.txt
python3 build_database.py   # data/analytics.db plus CSV exports
python3 run_queries.py      # results/*.csv and results/RESULTS.md
sqlite3 data/analytics.db < sql/queries/05_cohort_retention.sql
```
