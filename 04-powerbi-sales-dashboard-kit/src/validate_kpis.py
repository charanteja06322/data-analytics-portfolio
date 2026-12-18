"""Compute the 'answer key' for the Power BI measures in powerbi/measures.dax.

After building the report, put the same slicer selection on a card and compare it with
docs/expected_kpis.csv.  If a number differs, the DAX or the model relationships are wrong.

Run:  python src/build_star_schema.py && python src/validate_kpis.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def load() -> pd.DataFrame:
    f = pd.read_csv(DATA / "fact_sales.csv")
    d = pd.read_csv(DATA / "dim_date.csv", parse_dates=["date"])
    p = pd.read_csv(DATA / "dim_product.csv")
    r = pd.read_csv(DATA / "dim_region.csv")
    c = pd.read_csv(DATA / "dim_customer.csv")
    return (f.merge(d[["date_key", "date", "year", "month_num"]], on="date_key")
             .merge(p[["product_key", "category", "product_name"]], on="product_key")
             .merge(r[["region_key", "region"]], on="region_key")
             .merge(c[["customer_key", "segment"]], on="customer_key"))


def kpis(df: pd.DataFrame) -> dict[str, float]:
    kept = df[df["is_returned"] == 0]        # Revenue/Cost/Orders measures exclude returned lines
    rev, cost = kept["net_revenue"].sum(), kept["cost_amount"].sum()
    return {
        "Revenue": rev, "Cost": cost, "Gross Profit": rev - cost, "Gross Margin %": (rev - cost) / rev,
        "Orders": kept["order_id"].nunique(), "Units": kept["quantity"].sum(),
        "Active Customers": kept["customer_key"].nunique(), "Avg Order Value": rev / kept["order_id"].nunique(),
        "Return Rate %": (df["is_returned"] == 1).mean(),
    }


def main() -> None:
    df = load()
    rows = []
    for scope, sub in [("All dates", df), ("Year = 2023", df[df.year == 2023]), ("Year = 2024", df[df.year == 2024]),
                       ("Year = 2024, Category = Electronics", df[(df.year == 2024) & (df.category == "Electronics")]),
                       ("Year = 2024, Region = West", df[(df.year == 2024) & (df.region == "West")])]:
        rows += [(scope, k, round(v, 4)) for k, v in kpis(sub).items()]

    r23, r24 = kpis(df[df.year == 2023])["Revenue"], kpis(df[df.year == 2024])["Revenue"]
    rows += [("Year = 2024", "Revenue LY", round(r23, 4)), ("Year = 2024", "Revenue YoY %", round(r24 / r23 - 1, 4))]

    kept24 = df[(df.year == 2024) & (df.is_returned == 0)]
    ytd = kept24.groupby("month_num")["net_revenue"].sum().cumsum()
    rows += [("Year = 2024, Month = Jun", "Revenue YTD", round(ytd[6], 4)), ("Year = 2024, Month = Dec", "Revenue YTD", round(ytd[12], 4))]
    for cat, v in kept24.groupby("category")["net_revenue"].sum().items():
        rows.append((f"Year = 2024, Category = {cat}", "Revenue % of Total", round(v / kept24["net_revenue"].sum(), 4)))

    out = pd.DataFrame(rows, columns=["filter_context", "measure", "expected_value"])
    out.to_csv(ROOT / "docs" / "expected_kpis.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
