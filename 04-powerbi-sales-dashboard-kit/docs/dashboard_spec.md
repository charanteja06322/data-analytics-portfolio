# Dashboard spec: Sales Performance (3 pages)

Audience: regional sales managers and the head of e-commerce. Refreshed monthly.
Theme: `powerbi/theme.json` (View > Themes > Browse for themes).

## Business questions this report answers

1. Are we growing, and is growth ahead of last year? (Page 1)
2. Which categories and products make the profit, and how concentrated is it? (Page 2)
3. Which regions and customer segments are over- or under-performing? (Page 3)
4. Are returns eating the margin in any category? (Page 2)

## Page 1 - Executive overview

| Zone | Visual | Fields | Notes |
|---|---|---|---|
| Top row, left | Slicers | `dim_date[year]` (tile), `dim_region[region]` (tile), `dim_product[category]` (dropdown) | Sync across pages |
| KPI cards x5 | Card (new) | `[Revenue]`, `[Gross Margin %]`, `[Orders]`, `[Avg Order Value]`, `[Revenue YoY %]` | YoY card font colour from `[YoY Colour]` |
| Centre | Line + column | Axis `dim_date[month_name]` (sorted by `month_num`); columns `[Revenue]`, line `[Revenue LY]` | Title from `[Revenue Title]` |
| Right | Donut | Legend `dim_customer[segment]`, values `[Revenue]` | |

## Page 2 - Products and profitability

| Visual | Fields | Notes |
|---|---|---|
| Clustered bar | `dim_product[category]` by `[Gross Profit]`, data labels `[Gross Margin %]` | Sort by profit |
| Pareto combo chart | Columns `[Revenue]` by `dim_product[product_name]`, line `[Cumulative Revenue % (Products)]` | Sorted by revenue desc; add 80% constant line |
| Matrix | Rows `category` > `product_name`; values `[Revenue]`, `[Gross Margin %]`, `[Return Rate %]` | Data bars on revenue; red conditional format when return rate > 8% |
| Scatter | X `[Avg Order Value]`, Y `[Gross Margin %]`, size `[Revenue]`, details `category` | Spot high-revenue, low-margin categories |

## Page 3 - Regions and customers

| Visual | Fields | Notes |
|---|---|---|
| Filled map / bar | `dim_region[city]` by `[Revenue]` | Bar chart if maps are disabled in the tenant |
| Clustered column | `dim_region[region]` by `[Revenue]` and `[Revenue LY]` | |
| Table | `dim_customer[customer_name]`, `segment`, `[Revenue]`, `[Orders]` | Top N filter = 10 by `[Revenue]` |
| Drill-through | Right-click a region > "Region detail" page | Region detail shows the Page 1 KPIs for that region |

## Interaction and design rules

- Edit interactions: the donut and bar charts **cross-filter**; the KPI cards are not filtered by their own slicers' neighbours.
- One accent colour for "this" vs grey for "last year"; red/green only for variance.
- 16:9 canvas, 8-px grid, no more than 6 visuals per page, every visual titled with what it answers.
- Tooltips: add `[Orders]` and `[Return Rate %]` to the category bar tooltip.

## Build checklist (about 45 minutes)

1. `python src/build_star_schema.py` to create `data/*.csv` and `powerbi/load_data.pq`.
2. Power BI Desktop > Transform data > create text parameter `DataFolder`, then one blank query per table from `load_data.pq`.
3. Model view: set the five relationships in `docs/data_model.md`; mark `dim_date` as date table; sort `month_name` by `month_num`.
4. Create a blank table `_Measures` and paste `powerbi/measures.dax` (one measure each).
5. Apply the theme and build the three pages above.
6. **Reconcile:** set slicers to the contexts in `docs/expected_kpis.csv` (for example Year = 2024) and confirm every card matches.
7. Export a PDF and screenshots into `docs/screenshots/`, publish to Power BI Service and add the link to the project README.
