"""Create data/analytics.db (SQLite) with seeded SYNTHETIC e-commerce data.

Also exports each table to data/*.csv so the same data can be imported into
Supabase / Postgres / Oracle (see dialects/).

Run:  python build_database.py
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "analytics.db"
SEED = 7
N_CUSTOMERS = 1500
END = pd.Timestamp("2024-12-31")

CATEGORIES = {
    "Electronics": ["Wireless Mouse", "Mechanical Keyboard", "USB-C Hub", "Headphones", "Webcam", "Power Bank"],
    "Home Office": ["Desk Mat", "Ergonomic Chair", "Desk Lamp", "Monitor Arm", "Cable Organiser", "Footrest"],
    "Stationery": ["Notebook Pack", "Gel Pen Set", "Planner", "Markers", "Sticky Notes", "Desk Organiser"],
    "Fitness": ["Yoga Mat", "Resistance Bands", "Water Bottle", "Dumbbells", "Jump Rope", "Foam Roller"],
    "Kitchen": ["Coffee Grinder", "Chef Knife", "Lunch Box", "Cutting Board", "Kettle", "Air Fryer"],
}
CITIES = ["Hyderabad", "Bengaluru", "Mumbai", "Delhi", "Chennai", "Pune", "Kolkata", "Ahmedabad"]
FIRST = ["Aarav", "Priya", "Rahul", "Sneha", "Arjun", "Neha", "Vikram", "Anjali", "Rohan", "Kavya", "Ishaan", "Meera"]
LAST = ["Sharma", "Reddy", "Patel", "Iyer", "Nair", "Singh", "Khan", "Gupta", "Rao", "Mehta"]
# channel -> probability a customer places another order (drives retention differences)
CHANNELS = {"Organic Search": 0.62, "Paid Ads": 0.48, "Email": 0.70, "Referral": 0.74, "Social": 0.50}
ORDER_CHANNELS = ["Web", "Mobile App", "Marketplace"]
DISCOUNTS = [0, 0, 0, 0.05, 0.10, 0.15, 0.20]


def make_tables(rng: np.random.Generator) -> dict[str, pd.DataFrame]:
    # products
    rows = []
    for cat, names in CATEGORIES.items():
        base = {"Electronics": 60, "Home Office": 55, "Stationery": 12, "Fitness": 30, "Kitchen": 40}[cat]
        for n in names:
            price = round(base * rng.uniform(0.5, 2.2), 2)
            rows.append((n, cat, price, round(price * rng.uniform(0.35, 0.65), 2)))
    products = pd.DataFrame(rows, columns=["product_name", "category", "unit_price", "unit_cost"])
    products.insert(0, "product_id", range(1, len(products) + 1))
    pop = 1 / np.sqrt(products["unit_price"].to_numpy())
    pop /= pop.sum()

    # customers
    ch_names = list(CHANNELS)
    signup = pd.Timestamp("2023-01-01") + pd.to_timedelta(rng.integers(0, 700, N_CUSTOMERS), unit="D")
    customers = pd.DataFrame({
        "customer_id": range(1, N_CUSTOMERS + 1),
        "full_name": [f"{a} {b}" for a, b in zip(rng.choice(FIRST, N_CUSTOMERS), rng.choice(LAST, N_CUSTOMERS))],
        "city": rng.choice(CITIES, N_CUSTOMERS),
        "segment": rng.choice(["Consumer", "Small Business", "Corporate"], N_CUSTOMERS, p=[0.65, 0.25, 0.10]),
        "acquisition_channel": rng.choice(ch_names, N_CUSTOMERS, p=[0.30, 0.25, 0.15, 0.10, 0.20]),
        "signup_date": signup.strftime("%Y-%m-%d"),
    })

    # orders: each customer keeps ordering with a channel-dependent probability
    orders, items = [], []
    oid = iid = 0
    for c in customers.itertuples():
        p_cont = CHANNELS[c.acquisition_channel] + (0.08 if c.segment == "Corporate" else 0)
        t = pd.Timestamp(c.signup_date) + pd.Timedelta(days=int(rng.integers(0, 30)))
        while t <= END:
            oid += 1
            status = rng.choice(["Completed", "Cancelled", "Returned"], p=[0.89, 0.05, 0.06])
            orders.append((oid, c.customer_id, t.strftime("%Y-%m-%d"), status, rng.choice(ORDER_CHANNELS, p=[0.5, 0.35, 0.15])))
            for pid in rng.choice(products["product_id"], size=int(rng.integers(1, 4)), replace=False, p=pop):
                iid += 1
                items.append((iid, oid, int(pid), int(rng.integers(1, 4)), float(rng.choice(DISCOUNTS))))
            if rng.random() > p_cont:
                break
            t += pd.Timedelta(days=int(max(5, rng.exponential(55))))
    return {
        "customers": customers,
        "products": products,
        "orders": pd.DataFrame(orders, columns=["order_id", "customer_id", "order_date", "status", "channel"]),
        "order_items": pd.DataFrame(items, columns=["order_item_id", "order_id", "product_id", "quantity", "discount_pct"]),
    }


def main() -> None:
    DB.parent.mkdir(parents=True, exist_ok=True)
    tables = make_tables(np.random.default_rng(SEED))
    if DB.exists():
        DB.unlink()
    with sqlite3.connect(DB) as con:
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript((ROOT / "sql" / "01_schema.sql").read_text())
        for name in ["customers", "products", "orders", "order_items"]:  # parents first (FKs)
            tables[name].to_sql(name, con, if_exists="append", index=False)
            tables[name].to_csv(ROOT / "data" / f"{name}.csv", index=False)
        bad = con.execute("PRAGMA foreign_key_check").fetchall()
        assert not bad, f"foreign key violations: {bad[:3]}"
        counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    print("built", DB.name, counts)


if __name__ == "__main__":
    main()
