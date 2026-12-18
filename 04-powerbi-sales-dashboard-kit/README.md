# 04 - Power BI sales dashboard kit

Power BI (DAX, Power Query, data model) with Python for the data and the checks

Everything needed to build a three-page sales report in Power BI Desktop: a star schema, DAX measures, Power Query loaders, a theme, a page-by-page spec,
and a set of expected KPI values to check the measures against.

![Dashboard preview](docs/dashboard_preview.png)

This image is not a Power BI screenshot. `src/render_dashboard_preview.py` draws page 1 of the spec with matplotlib, using the same data.
There is no `.pbix` file in the repo, because Power BI Desktop only runs on Windows and I haven't built the report yet. The checklist at the end of
`docs/dashboard_spec.md` covers the steps.

## Files

| File | What it is |
|---|---|
| `src/build_star_schema.py` | Generates synthetic data: one fact table (9,030 sales lines) and four dimensions (731 days, 1,200 customers, 24 products, 8 cities), plus `powerbi/load_data.pq` |
| `powerbi/load_data.pq` | Power Query (M) code, one query per table, with column types set |
| `powerbi/measures.dax` | 18 measures: revenue, cost, margin, orders, AOV, return rate, YoY, YTD, rolling 3 months, share of total, rank, Pareto |
| `powerbi/theme.json` | Report theme |
| `docs/data_model.md` | Model diagram and notes on the choices I made |
| `docs/dashboard_spec.md` | The three pages, visual by visual, and the build checklist |
| `src/validate_kpis.py`, `docs/expected_kpis.csv` | KPI values for several filter contexts, calculated in pandas |

## Checking the measures
`validate_kpis.py` calculates each KPI in pandas for all dates, each year, one category and one region. Once the report is built, put the same
slicers on and compare the cards with `expected_kpis.csv`:

| Measure, Year = 2024 | Expected value |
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

I haven't run the DAX in Power BI Desktop, so these numbers are the only test it has had so far. A mismatch usually means a relationship points the wrong
way, the date table isn't marked as one, or a filter context is off.

## Modelling choices
- Star schema with a complete, marked date table. `SAMEPERIODLASTYEAR`, `TOTALYTD` and `DATESINPERIOD` give wrong results without one.
- Money columns sit on the fact table and are summed in measures, never dropped straight into a visual.
- Returns are a 0/1 flag. Revenue, Cost and Orders leave returned lines out, and Return Rate % counts every line.

## Run
```bash
pip install -r ../requirements.txt
python3 src/build_star_schema.py        # data/*.csv and powerbi/load_data.pq
python3 src/validate_kpis.py            # docs/expected_kpis.csv
python3 src/render_dashboard_preview.py # docs/dashboard_preview.png
```
