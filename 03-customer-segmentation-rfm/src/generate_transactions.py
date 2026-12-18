"""Generate a SYNTHETIC transaction log for 3,000 customers (2023-2024).

Customers follow different latent behaviours (loyal, big spender, lapsed, new ...)
so that the RFM analysis has real structure to discover.  The latent type is NOT
written to the output - the analysis only sees what a real transaction export has:
customer_id, order_date, order_value.

Run:  python src/generate_transactions.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEED = 11
N_CUSTOMERS = 3000
END = pd.Timestamp("2024-12-31")

# type: (share, orders per month, typical order value, first-purchase window, active months or None = until END)
TYPES = {
    "loyal":        (0.08, 0.55,  85, ("2023-01-01", "2024-06-30"), None),
    "big_spender":  (0.05, 0.10, 260, ("2023-01-01", "2024-09-30"), None),
    "regular":      (0.25, 0.18,  55, ("2023-01-01", "2024-12-15"), None),
    "occasional":   (0.42, 0.04,  40, ("2023-01-01", "2024-12-15"), None),
    "lapsed":       (0.20, 0.30,  60, ("2023-01-01", "2023-12-31"), (3, 9)),
}


def main() -> None:
    rng = np.random.default_rng(SEED)
    names = list(TYPES)
    shares = np.array([TYPES[n][0] for n in names])
    kinds = rng.choice(names, N_CUSTOMERS, p=shares / shares.sum())

    rows = []
    for cid, kind in enumerate(kinds, start=1):
        _, rate, value, (lo, hi), active = TYPES[kind]
        lo, hi = pd.Timestamp(lo), pd.Timestamp(hi)
        first = lo + pd.Timedelta(days=int(rng.integers(0, (hi - lo).days + 1)))
        until = END if active is None else min(END, first + pd.Timedelta(days=int(rng.integers(*active) * 30)))
        span_days = max((until - first).days, 1)
        extra = rng.poisson(rate * span_days / 30)
        days = np.sort(np.concatenate([[0], rng.integers(0, span_days + 1, extra)]))
        cust_value = value * rng.lognormal(0, 0.25)  # customer-level taste
        for d in days:
            rows.append((cid, (first + pd.Timedelta(days=int(d))).date(), round(cust_value * rng.lognormal(0, 0.35), 2)))

    tx = pd.DataFrame(rows, columns=["customer_id", "order_date", "order_value"])
    tx = tx.sort_values(["order_date", "customer_id"]).reset_index(drop=True)
    tx.insert(0, "transaction_id", [f"T{i:06d}" for i in range(1, len(tx) + 1)])
    tx.to_csv(ROOT / "data" / "transactions.csv", index=False)
    print(f"{len(tx):,} transactions, {tx.customer_id.nunique():,} customers, "
          f"{tx.order_date.min()} to {tx.order_date.max()}")


if __name__ == "__main__":
    main()
