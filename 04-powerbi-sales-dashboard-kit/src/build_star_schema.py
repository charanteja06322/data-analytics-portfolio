"""Build a SYNTHETIC star schema for the Power BI sales dashboard.

Outputs (data/): dim_date, dim_customer, dim_product, dim_region, fact_sales (CSV)
and powerbi/load_data.pq - a Power Query (M) script with correct column types for each table.

Run:  python src/build_star_schema.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SEED = 21
N_CUSTOMERS, N_ORDERS = 1200, 4500

PRODUCTS = {
    "Electronics": [("Wireless Mouse", 25, 9.5), ("Mechanical Keyboard", 79, 38), ("USB-C Hub", 45, 21),
                    ("Headphones", 129, 78), ("Webcam", 69, 30), ("Power Bank", 35, 14)],
    "Home Office": [("Desk Mat", 39, 14), ("Ergonomic Chair", 249, 170), ("Desk Lamp", 34, 15),
                    ("Monitor Arm", 59, 27), ("Cable Organiser", 14, 4), ("Footrest", 42, 18)],
    "Stationery":  [("Notebook Pack", 12.5, 4), ("Gel Pen Set", 9, 2.8), ("Planner", 18, 6.5),
                    ("Markers", 9.5, 3.4), ("Sticky Notes", 6, 1.8), ("Desk Organiser", 22, 8)],
    "Fitness":     [("Yoga Mat", 29, 12), ("Resistance Bands", 19, 6), ("Water Bottle", 16, 5.5),
                    ("Dumbbells", 149, 95), ("Jump Rope", 11, 3.5), ("Foam Roller", 27, 10)],
}
RETURN_P = {"Electronics": 0.09, "Home Office": 0.05, "Stationery": 0.03, "Fitness": 0.06}
GEO = [("Delhi", "North"), ("Hyderabad", "South"), ("Bengaluru", "South"), ("Chennai", "South"),
       ("Mumbai", "West"), ("Pune", "West"), ("Ahmedabad", "West"), ("Kolkata", "East")]
SEASON = {1: .9, 2: .85, 3: .95, 4: 1, 5: 1, 6: .95, 7: .95, 8: 1, 9: 1.05, 10: 1.1, 11: 1.5, 12: 1.6}


def m_type(dtype) -> str:
    if pd.api.types.is_integer_dtype(dtype):
        return "Int64.Type"
    if pd.api.types.is_float_dtype(dtype):
        return "type number"
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "type date"
    return "type text"


def build() -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(SEED)

    days = pd.date_range("2023-01-01", "2024-12-31")
    dim_date = pd.DataFrame({
        "date_key": days.strftime("%Y%m%d").astype(int), "date": days, "year": days.year,
        "quarter": "Q" + days.quarter.astype(str), "month_num": days.month, "month_name": days.strftime("%b"),
        "year_month": days.strftime("%Y-%m"), "week_of_year": days.isocalendar().week.astype(int).to_numpy(),
        "day_name": days.strftime("%a"), "is_weekend": (days.dayofweek >= 5).astype(int)})

    rows = [(c, n, p, k) for c, items in PRODUCTS.items() for n, p, k in items]
    dim_product = pd.DataFrame(rows, columns=["category", "product_name", "list_price", "unit_cost"])
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    dim_region = pd.DataFrame(GEO, columns=["city", "region"])
    dim_region.insert(0, "region_key", range(1, len(dim_region) + 1))

    reg_w = np.array([{"North": .2, "South": .3, "West": .3, "East": .2}[r] / sum(g[1] == r for g in GEO) for _, r in GEO])
    dim_customer = pd.DataFrame({
        "customer_key": range(1, N_CUSTOMERS + 1),
        "customer_name": [f"Customer {i:04d}" for i in range(1, N_CUSTOMERS + 1)],
        "segment": rng.choice(["Consumer", "Small Business", "Corporate"], N_CUSTOMERS, p=[.65, .25, .10]),
        "region_key": rng.choice(dim_region["region_key"], N_CUSTOMERS, p=reg_w / reg_w.sum()),
    })

    # orders -> lines
    w = days.month.map(SEASON).to_numpy() * (1 + 0.3 * np.arange(len(days)) / len(days))
    order_day = np.sort(rng.choice(len(days), N_ORDERS, p=w / w.sum()))
    cw = rng.pareto(2.0, N_CUSTOMERS) + 1
    cust = rng.choice(dim_customer["customer_key"], N_ORDERS, p=cw / cw.sum())
    region_of = dim_customer.set_index("customer_key")["region_key"]
    pop = 1 / np.sqrt(dim_product["list_price"].to_numpy())
    pop /= pop.sum()

    lines = []
    for oid, (d, c) in enumerate(zip(order_day, cust), start=1001):
        for pk in rng.choice(dim_product["product_key"], int(rng.integers(1, 4)), replace=False, p=pop):
            lines.append((oid, int(days[d].strftime("%Y%m%d")), int(c), int(pk), int(region_of[c]),
                          int(rng.integers(1, 4)), float(rng.choice([0, 0, 0, .05, .10, .15, .20]))))
    f = pd.DataFrame(lines, columns=["order_id", "date_key", "customer_key", "product_key", "region_key", "quantity", "discount_pct"])
    f = f.merge(dim_product[["product_key", "category", "list_price", "unit_cost"]], on="product_key")
    f["unit_price"] = (f["list_price"] * rng.uniform(0.98, 1.02, len(f))).round(2)
    f["gross_revenue"] = (f["quantity"] * f["unit_price"]).round(2)
    f["discount_amount"] = (f["gross_revenue"] * f["discount_pct"]).round(2)
    f["net_revenue"] = (f["gross_revenue"] - f["discount_amount"]).round(2)
    f["cost_amount"] = (f["quantity"] * f["unit_cost"]).round(2)
    f["is_returned"] = (rng.random(len(f)) < f["category"].map(RETURN_P)).astype(int)
    f = f.sort_values(["date_key", "order_id", "product_key"]).reset_index(drop=True)
    f.insert(0, "sales_id", range(1, len(f) + 1))
    fact_sales = f[["sales_id", "order_id", "date_key", "customer_key", "product_key", "region_key", "quantity",
                    "unit_price", "discount_pct", "gross_revenue", "discount_amount", "net_revenue", "cost_amount", "is_returned"]]
    return {"dim_date": dim_date, "dim_customer": dim_customer, "dim_product": dim_product,
            "dim_region": dim_region, "fact_sales": fact_sales}


def power_query(tables: dict[str, pd.DataFrame]) -> str:
    out = ["// Power Query (M) loader - generated by src/build_star_schema.py",
           "// 1) Home > Transform data > New Source > Blank Query > Advanced Editor, paste ONE block per query.",
           "// 2) Create a text parameter named DataFolder, e.g. C:\\path\\to\\04-powerbi-sales-dashboard-kit\\data\\",
           ""]
    for name, df in tables.items():
        types = ", ".join(f'{{"{c}", {m_type(t)}}}' for c, t in df.dtypes.items())
        out += [f"// ---- query: {name} ----",
                "let",
                f'    Source   = Csv.Document(File.Contents(DataFolder & "{name}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
                "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
                f"    Typed    = Table.TransformColumnTypes(Promoted, {{{types}}}, \"en-US\")",
                "in",
                "    Typed", ""]
    return "\n".join(out)


def main() -> None:
    DATA.mkdir(exist_ok=True)
    tables = build()
    for name, df in tables.items():
        df.to_csv(DATA / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    (ROOT / "powerbi" / "load_data.pq").write_text(power_query(tables))
    print({k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    main()
