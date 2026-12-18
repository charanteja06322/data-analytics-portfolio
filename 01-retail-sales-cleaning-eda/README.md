# 01 - Retail sales: cleaning and EDA

Python (Pandas, NumPy, Matplotlib)

A raw orders export with problems I'd expect from a real one: dates in four formats, mixed upper/lower case, region typos, `$` signs inside
price columns, duplicate rows, blanks, and a few prices 100 times too large. `src/clean_data.py` fixes them and counts each fix.
`src/analyze.py` then answers six questions: revenue trend, which categories and products make profit, weak regions, whether
discounts pay off, shipping speed by region, and returns.

## Data
The data is synthetic. `src/generate_raw_data.py` builds a clean orders table first and then damages it on purpose, which also means
I can check that the cleaning put things back. Run it with the same seed and you get the same file. The numbers below say something
about this generated data, not about any real business.

## Cleaning
The table is written to `reports/data_quality_report.md` on every run.

- Raw rows: **5,150**
- Clean rows: **4,948** (202 removed, mostly exact duplicates)
- Clean date range: 2023-01-01 to 2024-12-31

| Issue found | Rows affected | Treatment |
|---|---:|---|
| Duplicate order rows | 150 | Dropped; kept first occurrence per order_id |
| Order dates in mixed formats (not ISO) | 2,213 | Parsed with 4 known formats; slashed dates read as DD/MM/YYYY |
| Unparseable order dates | 0 | Row dropped (cannot place order in time) |
| Ship date earlier than order date | 38 | Values swapped (columns keyed in wrong order) |
| Region spelling / case variants | 1,382 | Case/space normalised; typos matched with difflib (cutoff 0.6) |
| Region could not be resolved | 0 | Row dropped |
| Category / product label case variants | 419 | Product matched case-insensitively; category taken from the product reference table |
| Missing quantity | 52 | Row dropped (revenue cannot be computed) |
| Negative quantity | 20 | Treated as sign typo -> absolute value (returns are tracked via order_status) |
| Unit price with $ symbol | 1,550 | Symbol stripped |
| Missing unit price | 109 | Imputed with the product's median price |
| Price outliers (>3x product median, 100x decimal slip) | 26 | Replaced with product median price |
| Invalid or missing e-mail | 253 | Set to NaN and flagged in email_valid; order kept |

Decisions I made and would want to confirm with whoever owns the data:
- Slashed dates (05/03/2024) are read as day/month/year.
- A missing quantity drops the row, because revenue can't be calculated. A missing price is filled with that product's median price.
- A negative quantity is treated as a sign typo (absolute value). Returns are tracked separately through `order_status`.
- Invalid e-mails are set to blank and flagged, and the order is kept.
- Category comes from the product reference table, not from the messy category column.

The script finishes with `assert` checks: unique order IDs, positive quantities and prices, discounts between 0 and 50%, ship date never before order date, no blanks in key columns.

## Findings
1. Revenue grew 20% year on year ($98,097 in 2023 to $117,978 in 2024). Sales are seasonal: December was the best month, and October to December brought in 34% of 2024 revenue.
2. Electronics earns the most profit ($30,144, 29% of total), but Stationery has the best margin (63%) and Home Office the thinnest (44%). The top 3 products (Mechanical Keyboard, Monitor Arm, Desk Mat) generate 25% of all profit.
3. West leads on revenue ($51,974); Central trails ($34,391). Average order value is similar across regions ($49 to $53), so the gap is an order-volume gap, not a basket-size gap.
4. Discounts of 20% or more do not pay for themselves. Margin falls from 53% at full price to 37%, and profit per order from $26 to $20, while average basket size only moves from 1.54 to 2.06 units. Deep discounts are applied to 15% of completed orders.
5. Central ships slowest: 6.4 days on average and 82% of orders take more than 5 days, versus 2.5 days in North. It is also the lowest-revenue region; this data cannot show that slow delivery is the cause. A first thing to test would be repeat-order rate by delivery time.
6. Return rate is 7.6% overall, highest in Stationery (8.2%) and lowest in Electronics (6.7%).
7. Credit Card is the most-used payment method (34% of completed orders).

| | |
|---|---|
| ![Monthly revenue](reports/figures/01_monthly_revenue.png) | ![Category and product profit](reports/figures/02_category_product_profit.png) |
| ![Discount impact](reports/figures/03_discount_impact.png) | ![Region revenue and shipping](reports/figures/04_region_revenue_and_shipping.png) |

## Run
```bash
pip install -r ../requirements.txt
python3 src/generate_raw_data.py   # writes data/raw/
python3 src/clean_data.py          # writes data/processed/ and the quality report
python3 src/analyze.py             # writes reports/figures/ and reports/findings.md
```

## With real data
I would first ask which date format the source system uses, and check whether the extreme prices come from one system or one
user. The discount result compares different products and months, so before recommending anything I'd redo it on matched products and periods.
