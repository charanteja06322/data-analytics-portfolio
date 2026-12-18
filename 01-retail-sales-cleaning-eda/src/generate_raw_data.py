"""Generate a deliberately messy retail-orders extract (SYNTHETIC data).

Why synthetic?  Real company data can't be published, and public datasets rarely
come with the kind of problems analysts meet on day one.  This script builds a
clean "truth" table first, then injects realistic data-entry problems so the
cleaning pipeline in ``clean_data.py`` has something real to fix.

Run:  python src/generate_raw_data.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

SEED = 42
N_ORDERS = 5000
N_CUSTOMERS = 900

# product, category, list price, unit cost
PRODUCTS = [
    ("Wireless Mouse", "Electronics", 24.99, 9.50),
    ("Mechanical Keyboard", "Electronics", 79.00, 38.00),
    ("USB-C Hub", "Electronics", 45.00, 21.00),
    ("Noise-Cancelling Headphones", "Electronics", 129.00, 78.00),
    ("Desk Mat", "Home Office", 39.00, 14.00),
    ("Ergonomic Chair", "Home Office", 249.00, 170.00),
    ("LED Desk Lamp", "Home Office", 34.00, 15.00),
    ("Monitor Arm", "Home Office", 59.00, 27.00),
    ("Notebook Pack", "Stationery", 12.50, 4.00),
    ("Gel Pen Set", "Stationery", 8.99, 2.80),
    ("Planner", "Stationery", 18.00, 6.50),
    ("Whiteboard Markers", "Stationery", 9.50, 3.40),
    ("Yoga Mat", "Fitness", 29.00, 12.00),
    ("Resistance Bands", "Fitness", 19.00, 6.00),
    ("Water Bottle", "Fitness", 16.00, 5.50),
    ("Adjustable Dumbbells", "Fitness", 149.00, 95.00),
]

REGIONS = ["North", "South", "East", "West", "Central"]
REGION_WEIGHTS = [0.22, 0.20, 0.18, 0.25, 0.15]
# average days to ship (Central is deliberately slow - something for EDA to find)
REGION_SHIP_DAYS = {"North": 2.5, "South": 4.0, "East": 3.0, "West": 3.0, "Central": 6.5}
REGION_TYPOS = {"North": "Nroth", "South": "Souht", "East": "Eats", "West": "Wset", "Central": "Centrl"}

SEASON = {1: 0.90, 2: 0.85, 3: 0.95, 4: 1.0, 5: 1.0, 6: 0.95,
          7: 0.95, 8: 1.0, 9: 1.05, 10: 1.10, 11: 1.50, 12: 1.60}

DISCOUNTS = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
DISCOUNT_P = [0.45, 0.15, 0.15, 0.10, 0.10, 0.05]

PAYMENTS = ["Credit Card", "Debit Card", "PayPal", "Bank Transfer", "Cash on Delivery"]
PAYMENT_P = [0.35, 0.25, 0.20, 0.10, 0.10]

STATUSES = ["Completed", "Cancelled", "Returned", "Pending"]
STATUS_P = [0.85, 0.05, 0.07, 0.03]

FIRST = ["Aarav", "Priya", "Rahul", "Sneha", "Arjun", "Neha", "Vikram", "Anjali", "Rohan", "Kavya",
         "Emma", "Liam", "Olivia", "Noah", "Sophia", "Mason", "Ava", "Lucas", "Mia", "Ethan"]
LAST = ["Sharma", "Reddy", "Patel", "Iyer", "Nair", "Singh", "Khan", "Gupta",
        "Smith", "Johnson", "Brown", "Davis", "Miller", "Wilson", "Taylor", "Clark"]

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y", "%Y/%m/%d"]
DATE_FORMAT_P = [0.55, 0.20, 0.15, 0.10]


def build_truth(rng: np.random.Generator) -> pd.DataFrame:
    """Create the clean 'ground truth' orders table."""
    days = pd.date_range("2023-01-01", "2024-12-31")
    trend = 1 + 0.35 * np.arange(len(days)) / len(days)  # business grows ~35% over 2 years
    w = days.month.map(SEASON).to_numpy() * trend
    order_dates = days[rng.choice(len(days), N_ORDERS, p=w / w.sum())].sort_values()

    # customers: a few buy often, most buy rarely
    cust_w = rng.pareto(2.0, N_CUSTOMERS) + 1
    cust_w /= cust_w.sum()
    cust_first = rng.choice(FIRST, N_CUSTOMERS)
    cust_last = rng.choice(LAST, N_CUSTOMERS)
    cust_region = rng.choice(REGIONS, N_CUSTOMERS, p=REGION_WEIGHTS)
    cust_idx = rng.choice(N_CUSTOMERS, N_ORDERS, p=cust_w)

    prices = np.array([p[2] for p in PRODUCTS])
    pop = 1 / np.sqrt(prices)  # cheaper products sell more often
    prod_idx = rng.choice(len(PRODUCTS), N_ORDERS, p=pop / pop.sum())

    discount = rng.choice(DISCOUNTS, N_ORDERS, p=DISCOUNT_P)
    qty = 1 + rng.poisson(0.6, N_ORDERS)
    qty = np.where(prices[prod_idx] > 100, 1 + (rng.random(N_ORDERS) < 0.10), qty)
    qty = qty + (rng.random(N_ORDERS) < discount * 2)  # discounts nudge basket size a little
    qty = np.clip(qty, 1, 6)

    region = cust_region[cust_idx]
    ship_mean = np.array([REGION_SHIP_DAYS[r] for r in region])
    ship_days = np.clip(np.round(rng.normal(ship_mean, 1.0)), 1, 14).astype(int)
    status = rng.choice(STATUSES, N_ORDERS, p=STATUS_P)

    df = pd.DataFrame({
        "order_id": [f"ORD-{100001 + i}" for i in range(N_ORDERS)],
        "order_date": order_dates,
        "customer_id": [f"C{c + 1:04d}" for c in cust_idx],
        "customer_name": [f"{cust_first[c]} {cust_last[c]}" for c in cust_idx],
        "customer_email": [f"{cust_first[c]}.{cust_last[c]}{c + 1}@example.com".lower() for c in cust_idx],
        "region": region,
        "product": [PRODUCTS[i][0] for i in prod_idx],
        "category": [PRODUCTS[i][1] for i in prod_idx],
        "quantity": qty,
        "unit_price": np.round(prices[prod_idx] * rng.uniform(0.97, 1.03, N_ORDERS), 2),
        "discount": discount,
        "payment_method": rng.choice(PAYMENTS, N_ORDERS, p=PAYMENT_P),
        "order_status": status,
    })
    ship = df["order_date"] + pd.to_timedelta(ship_days, unit="D")
    df["ship_date"] = ship.where(df["order_status"].isin(["Completed", "Returned"]))
    return df


def fmt_dates(series: pd.Series, rng: np.random.Generator) -> list[str]:
    choice = rng.choice(len(DATE_FORMATS), len(series), p=DATE_FORMAT_P)
    return ["" if pd.isna(d) else d.strftime(DATE_FORMATS[c]) for d, c in zip(series, choice)]


def messy_case(value: str, rng: np.random.Generator, pad: float, case: float) -> str:
    r = rng.random()
    if r < pad:
        return f"  {value} "
    if r < pad + case:
        return value.upper() if rng.random() < 0.5 else value.lower()
    return value


def make_messy(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    n = len(df)
    df = df.copy()

    # a few shipping dates were keyed before the order date (columns swapped by mistake)
    swap = df.index[(rng.random(n) < 0.008) & df["ship_date"].notna()]
    df.loc[swap, ["order_date", "ship_date"]] = df.loc[swap, ["ship_date", "order_date"]].to_numpy()

    raw = pd.DataFrame({"order_id": df["order_id"]})
    raw["order_date"] = fmt_dates(df["order_date"], rng)
    raw["ship_date"] = fmt_dates(df["ship_date"], rng)
    raw["customer_id"] = df["customer_id"]
    raw["customer_name"] = [messy_case(v, rng, 0.10, 0.20) for v in df["customer_name"]]

    email = df["customer_email"].copy()
    r = rng.random(n)
    email[r < 0.03] = email[r < 0.03].str.replace("@", "", regex=False)  # invalid
    email[(r >= 0.03) & (r < 0.05)] = ""                                 # missing
    raw["customer_email"] = email

    region = []
    for v in df["region"]:
        x = rng.random()
        if x < 0.62:
            region.append(v)
        elif x < 0.74:
            region.append(v.lower())
        elif x < 0.82:
            region.append(v.upper())
        elif x < 0.92:
            region.append(f" {v} ")
        else:
            region.append(REGION_TYPOS[v])
    raw["region"] = region

    raw["category"] = [messy_case(v, rng, 0.05, 0.08) for v in df["category"]]
    raw["product"] = [messy_case(v, rng, 0.05, 0.05) for v in df["product"]]

    qty = df["quantity"].astype(float).astype(str).str.replace(r"\.0$", "", regex=True)
    r = rng.random(n)
    qty[r < 0.010] = ""                                 # missing
    neg = (r >= 0.010) & (r < 0.015)
    qty[neg] = "-" + qty[neg]                           # sign typo
    raw["quantity"] = qty

    price = df["unit_price"].astype(float)
    p_str = price.map(lambda v: f"{v:.2f}")
    r = rng.random(n)
    p_str[r < 0.30] = "$" + p_str[r < 0.30]
    out = (r >= 0.30) & (r < 0.305)                     # decimal-shift outliers
    p_str[out] = (price[out] * 100).map(lambda v: f"{v:.2f}")
    p_str[(r >= 0.305) & (r < 0.325)] = ""              # missing price
    raw["unit_price"] = p_str

    disc = []
    for d in df["discount"]:
        x = rng.random()
        if d == 0:
            disc.append("" if x < 0.2 else ("0%" if x < 0.4 else "0"))
        else:
            disc.append(f"{int(round(d * 100))}%" if x < 0.4 else str(d))
    raw["discount"] = disc

    pay = []
    for v in df["payment_method"]:
        x = rng.random()
        if x < 0.75:
            pay.append(v)
        elif x < 0.85:
            pay.append(v.lower())
        elif x < 0.93:
            pay.append(v.upper())
        else:
            pay.append("COD" if v == "Cash on Delivery" else f"{v} ")
    raw["payment_method"] = pay

    stat = []
    for v in df["order_status"]:
        x = rng.random()
        if x < 0.85:
            stat.append(v)
        elif x < 0.93:
            stat.append(v.lower())
        elif v == "Cancelled":
            stat.append("Canceled")
        elif v == "Completed":
            stat.append("COMPLETE")
        else:
            stat.append(v.upper())
    raw["order_status"] = stat

    # exact and near duplicates (e.g. an order exported twice)
    dup = raw.sample(frac=0.03, random_state=SEED).copy()
    flip = rng.random(len(dup)) < 0.35
    dup.loc[flip, "customer_name"] = dup.loc[flip, "customer_name"].str.upper()
    raw = pd.concat([raw, dup], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)
    return raw


def main() -> None:
    rng = np.random.default_rng(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    truth = build_truth(rng)
    raw = make_messy(truth, rng)
    raw.to_csv(RAW_DIR / "retail_orders_raw.csv", index=False)

    pd.DataFrame(PRODUCTS, columns=["product", "category", "list_price", "unit_cost"]).to_csv(
        RAW_DIR / "product_reference.csv", index=False)

    print(f"wrote {len(raw):,} raw rows ({len(truth):,} true orders + duplicates) -> {RAW_DIR}")


if __name__ == "__main__":
    main()
