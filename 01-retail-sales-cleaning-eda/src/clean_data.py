"""Clean the raw retail-orders extract and write a data-quality report.

Every fix is counted, so the report shows *what was wrong, how much, and what
rule was applied* - the first thing a reviewer asks about a cleaning script.

Run:  python src/clean_data.py
"""
from __future__ import annotations

import difflib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y", "%Y/%m/%d"]  # DD/MM/YYYY is assumed for slashed dates
CANON_REGIONS = ["North", "South", "East", "West", "Central"]
PAYMENT_MAP = {
    "credit card": "Credit Card", "debit card": "Debit Card", "paypal": "PayPal",
    "bank transfer": "Bank Transfer", "cash on delivery": "Cash on Delivery", "cod": "Cash on Delivery",
}
STATUS_MAP = {
    "completed": "Completed", "complete": "Completed", "cancelled": "Cancelled",
    "canceled": "Cancelled", "returned": "Returned", "pending": "Pending",
}
EMAIL_RE = r"^[\w.+-]+@[\w-]+\.[\w.]+$"

log: list[tuple[str, int, str]] = []  # (issue, rows affected, treatment)


def note(issue: str, rows: int, treatment: str) -> None:
    log.append((issue, int(rows), treatment))


def parse_mixed_dates(s: pd.Series) -> pd.Series:
    """Try each known format in turn; anything left over becomes NaT."""
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        todo = out.isna() & s.notna()
        if not todo.any():
            break
        out[todo] = pd.to_datetime(s[todo], format=fmt, errors="coerce")
    return out


def standardise_region(s: pd.Series) -> pd.Series:
    lookup = {r.lower(): r for r in CANON_REGIONS}

    def fix(v):
        if pd.isna(v):
            return np.nan
        if v in lookup:
            return lookup[v]
        close = difflib.get_close_matches(v, list(lookup), n=1, cutoff=0.6)  # catches typos like 'Nroth'
        return lookup[close[0]] if close else np.nan

    return s.str.strip().str.lower().map(fix)


def parse_discount(s: pd.Series) -> pd.Series:
    is_pct = s.str.contains("%", na=False)
    num = pd.to_numeric(s.str.replace("%", "", regex=False), errors="coerce")
    num = num.where(~is_pct, num / 100)      # '10%' -> 0.10
    num = num.where(~(num > 1), num / 100)   # bare '10' -> 0.10
    return num.fillna(0).clip(0, 0.5)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW / "retail_orders_raw.csv", dtype=str, keep_default_na=False)
    ref = pd.read_csv(RAW / "product_reference.csv")
    n_raw = len(df)

    # 0. blanks -> proper missing values, trim whitespace everywhere
    df = df.apply(lambda c: c.str.strip()).replace("", np.nan)

    # 1. duplicates (same order exported twice, sometimes with different name casing)
    before = len(df)
    df = df.drop_duplicates(subset="order_id", keep="first").reset_index(drop=True)
    note("Duplicate order rows", before - len(df), "Dropped; kept first occurrence per order_id")

    # 2. dates in four different formats
    od, sd = parse_mixed_dates(df["order_date"]), parse_mixed_dates(df["ship_date"])
    note("Order dates in mixed formats (not ISO)", (df["order_date"].str.match(r"^\d{4}-\d{2}-\d{2}$") == False).sum(),  # noqa: E712
         "Parsed with 4 known formats; slashed dates read as DD/MM/YYYY")
    note("Unparseable order dates", od.isna().sum(), "Row dropped (cannot place order in time)")
    df["order_date"], df["ship_date"] = od, sd
    df = df[df["order_date"].notna()].copy()

    swapped = df["ship_date"] < df["order_date"]
    df.loc[swapped, ["order_date", "ship_date"]] = df.loc[swapped, ["ship_date", "order_date"]].to_numpy()
    note("Ship date earlier than order date", swapped.sum(), "Values swapped (columns keyed in wrong order)")

    # 3. text standardisation
    df["customer_name"] = df["customer_name"].str.replace(r"\s+", " ", regex=True).str.title()

    region = standardise_region(df["region"])
    exact = df["region"].str.strip().isin(CANON_REGIONS)
    note("Region spelling / case variants", (~exact).sum(), "Case/space normalised; typos matched with difflib (cutoff 0.6)")
    note("Region could not be resolved", region.isna().sum(), "Row dropped")
    df["region"] = region

    df["payment_method"] = df["payment_method"].str.lower().map(PAYMENT_MAP)
    df["order_status"] = df["order_status"].str.lower().map(STATUS_MAP)
    df = df.dropna(subset=["region", "payment_method", "order_status"]).copy()

    # product / category: the reference table is the single source of truth
    canon_prod = {p.lower(): p for p in ref["product"]}
    df["product"] = df["product"].str.lower().map(canon_prod)
    cat_of = ref.set_index("product")["category"]
    cat_raw = df["category"]
    df["category"] = df["product"].map(cat_of)
    note("Category / product label case variants", (cat_raw != df["category"]).sum(),
         "Product matched case-insensitively; category taken from the product reference table")
    df = df.dropna(subset=["product"]).copy()

    # 4. numerics
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    note("Missing quantity", df["quantity"].isna().sum(), "Row dropped (revenue cannot be computed)")
    df = df[df["quantity"].notna()].copy()
    neg = df["quantity"] < 0
    note("Negative quantity", neg.sum(), "Treated as sign typo -> absolute value (returns are tracked via order_status)")
    df["quantity"] = df["quantity"].abs().astype(int)

    price = pd.to_numeric(df["unit_price"].str.replace(r"[$,]", "", regex=True), errors="coerce")
    med = price.groupby(df["product"]).transform("median")
    outlier = price > 3 * med
    missing = price.isna()
    note("Unit price with $ symbol", df["unit_price"].str.startswith("$", na=False).sum(), "Symbol stripped")
    note("Missing unit price", missing.sum(), "Imputed with the product's median price")
    note("Price outliers (>3x product median, 100x decimal slip)", outlier.sum(), "Replaced with product median price")
    price = price.mask(outlier | missing, med)
    df["unit_price"] = price.round(2)

    df["discount"] = parse_discount(df["discount"])

    # 5. e-mail validity (flag, don't delete the order)
    email = df["customer_email"].str.lower()
    valid = email.str.match(EMAIL_RE, na=False)
    note("Invalid or missing e-mail", (~valid).sum(), "Set to NaN and flagged in email_valid; order kept")
    df["customer_email"] = email.where(valid)
    df["email_valid"] = valid

    # 6. derived business metrics
    df = df.merge(ref[["product", "unit_cost"]], on="product", how="left")
    df["gross_revenue"] = (df["quantity"] * df["unit_price"]).round(2)
    df["discount_amount"] = (df["gross_revenue"] * df["discount"]).round(2)
    df["net_revenue"] = (df["gross_revenue"] - df["discount_amount"]).round(2)
    df["cost"] = (df["quantity"] * df["unit_cost"]).round(2)
    df["profit"] = (df["net_revenue"] - df["cost"]).round(2)
    df["ship_days"] = (df["ship_date"] - df["order_date"]).dt.days
    df["order_month"] = df["order_date"].dt.to_period("M").astype(str)

    cols = ["order_id", "order_date", "order_month", "ship_date", "ship_days", "customer_id", "customer_name",
            "customer_email", "email_valid", "region", "category", "product", "quantity", "unit_price", "discount",
            "gross_revenue", "discount_amount", "net_revenue", "cost", "profit", "payment_method", "order_status"]
    df = df[cols].sort_values("order_date").reset_index(drop=True)

    # 7. sanity checks - fail loudly rather than ship bad data
    assert df["order_id"].is_unique
    assert (df["quantity"] > 0).all() and (df["unit_price"] > 0).all()
    assert df["discount"].between(0, 0.5).all()
    assert (df["ship_days"].dropna() >= 0).all()
    assert df[["region", "category", "product", "order_status", "payment_method"]].notna().all().all()

    df.to_csv(OUT / "retail_orders_clean.csv", index=False)

    # data-quality report
    lines = [
        "# Data quality report", "",
        f"- Raw rows: **{n_raw:,}**",
        f"- Clean rows: **{len(df):,}** ({n_raw - len(df):,} removed, mostly exact duplicates)",
        f"- Clean date range: {df['order_date'].min():%Y-%m-%d} to {df['order_date'].max():%Y-%m-%d}", "",
        "| Issue found | Rows affected | Treatment |", "|---|---:|---|",
    ]
    lines += [f"| {i} | {r:,} | {t} |" for i, r, t in log]
    (REPORTS / "data_quality_report.md").write_text("\n".join(lines) + "\n")

    print("\n".join(lines))


if __name__ == "__main__":
    main()
