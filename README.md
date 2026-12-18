# Data analytics portfolio

Four small projects using Python (Pandas, NumPy), SQL and Power BI. Each folder has its own README covering the question, the method and
what I haven't verified.

All the data is synthetic. Seeded scripts in each folder generate it, so re-running gives identical files and nothing comes from a real
company. What the results say depends on how I set up the generators; the part to look at is the method.

| Project | Question | Tools |
|---|---|---|
| [01 Retail sales: cleaning and EDA](01-retail-sales-cleaning-eda) | Where does profit come from, and do discounts pay off? | Pandas, NumPy, Matplotlib |
| [02 SQL analytics](02-sql-business-analytics) | Growth, retention, customer value, product mix | CTEs, window functions; Oracle and Postgres/Supabase versions |
| [03 RFM segmentation](03-customer-segmentation-rfm) | Which customers to keep, win back or stop spending on | Pandas, cohort analysis |
| [04 Power BI dashboard kit](04-powerbi-sales-dashboard-kit) | Executive sales view | Star schema, DAX, Power Query |

## Run everything
```bash
git clone https://github.com/charanteja06322/data-analytics-portfolio.git
cd data-analytics-portfolio
pip install -r requirements.txt
./run_all.sh     # rebuilds all data, tables, charts and reports, about 10 seconds
```
Python 3.9 or newer. Each folder also runs on its own.

## What has and hasn't been tested
Tested: all four pipelines run from a fresh clone and reproduce the committed outputs. The SQL results match separate pandas calculations.

Not tested:
- The Oracle and Postgres/Supabase SQL files, which I translated by hand and haven't run.
- The DAX measures and Power Query code, which I haven't run in Power BI Desktop. There is no `.pbix`, and the dashboard image is a Python drawing.
