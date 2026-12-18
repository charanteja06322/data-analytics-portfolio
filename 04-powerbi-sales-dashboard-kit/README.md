# 04 - Power BI sales dashboard kit (star schema, DAX, Power Query)

**Tools:** Power BI (DAX, Power Query M, data modelling), Python (data build and independent KPI check)

Everything needed to build a three-page Sales Performance report in Power BI Desktop, plus an independent "answer key" to prove
the measures are right.

![Dashboard preview](docs/dashboard_preview.png)

> **This preview is rendered in Python, not a Power BI screenshot.** It draws page 1 of the layout specified in
> [`docs/dashboard_spec.md`](docs/dashboard_spec.md) from the same data. **The kit does not include a `.pbix` file**: Power BI Desktop
> runs on Windows and I have not built the report here. The build checklist takes about 45 minutes.

## What is in the kit

| File | Purpose |
|---|---|
| [`src/build_star_schema.py`](src/build_star_schema.py) | Generates a synthetic star schema (1 fact, 4 dimensions; 9,030 sales lines, 731 days) and the Power Query script |
| [`powerbi/load_data.pq`](powerbi/load_data.pq) | Power Query (M) loaders with typed columns, one query per table |
| [`powerbi/measures.dax`](powerbi/measures.dax) | 18 documented measures: revenue, margin, AOV, return rate, YoY, YTD, rolling 3M, share of total, ranking, Pareto |
| [`powerbi/theme.json`](powerbi/theme.json) | Report theme (colours, text classes) |
| [`docs/data_model.md`](docs/data_model.md) | Star schema diagram (Mermaid), grain, and modelling decisions to explain in interviews |
| [`docs/dashboard_spec.md`](docs/dashboard_spec.md) | Page-by-page visual spec, interaction rules, build checklist |
| [`src/validate_kpis.py`](src/validate_kpis.py) -> [`docs/expected_kpis.csv`](docs/expected_kpis.csv) | KPI values per filter context, calculated independently in pandas |

## How the measures are checked
`validate_kpis.py` computes each KPI in pandas for several filter contexts (all dates, each year, a category, a region).
After building the report, set the same slicers and confirm each card matches `expected_kpis.csv`. For example:

| Measure (Year = 2024) | Expected value |
|---|---:|
| Revenue | $255,204.41 |
| Cost | $126,564.00 |
| Gross Profit | $128,640.41 |
| Gross Margin % | 50.4% |
| Orders | 2,387 |
| Units | 9,130 |
| Active Customers | 917 |
| Avg Order Value | $106.91 |
| Return Rate % | 4.9% |
| Revenue LY | $223,410.27 |
| Revenue YoY % | 14.2% |

**Status:** the DAX has **not** been executed in Power BI Desktop in this repo; the expected values exist precisely so that any
discrepancy (wrong relationship direction, unmarked date table, filter-context mistake) shows up immediately.

## Why it is built this way
- **Star schema** with a contiguous, marked date table, so `SAMEPERIODLASTYEAR`, `TOTALYTD` and `DATESINPERIOD` behave.
- **Measures, not calculated columns,** for everything that aggregates; money lives on the fact table.
- **Returns as a flag:** Revenue, Cost and Orders exclude returned lines, while `Return Rate %` uses all lines. This definition is
  stated in the measure file so nobody has to guess.

## Run it
```bash
pip install -r ../requirements.txt
python src/build_star_schema.py        # data/*.csv + powerbi/load_data.pq
python src/validate_kpis.py            # docs/expected_kpis.csv
python src/render_dashboard_preview.py # docs/dashboard_preview.png
```
Then follow the **Build checklist** in [`docs/dashboard_spec.md`](docs/dashboard_spec.md).
