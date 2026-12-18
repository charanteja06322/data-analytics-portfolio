"""Answer business questions from the cleaned orders and save charts + findings.

Questions
  1. How is revenue trending, and how strong is seasonality?
  2. Which categories / products make the money (profit, not just revenue)?
  3. Which regions under-perform, and why?
  4. Do discounts pay for themselves?
  5. Is fulfilment speed uneven across regions?
  6. Where are returns concentrated?

"Revenue" = net revenue (after discount) on Completed orders.

Run:  python src/analyze.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "retail_orders_clean.csv"
FIG = ROOT / "reports" / "figures"
REPORTS = ROOT / "reports"

BLUE, ORANGE, GREY, RED = "#2F5D8A", "#E07A3F", "#9AA5B1", "#C0392B"
plt.rcParams.update({
    "figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "axes.titleweight": "bold", "axes.titlesize": 12,
    "font.size": 10,
})


def money(v: float) -> str:
    return f"${v:,.0f}"


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA, parse_dates=["order_date", "ship_date"])
    done = df[df["order_status"] == "Completed"].copy()
    done["year"], done["month"] = done["order_date"].dt.year, done["order_date"].dt.month
    findings: list[str] = []

    # 1. revenue trend ---------------------------------------------------------
    by_year = done.groupby("year")["net_revenue"].sum()
    growth = by_year[2024] / by_year[2023] - 1
    monthly = done.pivot_table(index="month", columns="year", values="net_revenue", aggfunc="sum")
    peak_m = monthly[2024].idxmax()
    q4_share = monthly.loc[[10, 11, 12], 2024].sum() / monthly[2024].sum()
    findings.append(
        f"**Revenue grew {growth:.0%} year on year** ({money(by_year[2023])} in 2023 to {money(by_year[2024])} in 2024). "
        f"Sales are seasonal: {pd.Timestamp(2024, peak_m, 1):%B} was the best month, and October to December brought in "
        f"{q4_share:.0%} of 2024 revenue.")

    fig, ax = plt.subplots(figsize=(8, 4))
    labels = [pd.Timestamp(2024, m, 1).strftime("%b") for m in monthly.index]
    ax.plot(labels, monthly[2023], marker="o", color=GREY, label="2023")
    ax.plot(labels, monthly[2024], marker="o", color=BLUE, label="2024")
    ax.set(title="Monthly net revenue: 2024 vs 2023", ylabel="Net revenue ($)")
    ax.yaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
    ax.legend(frameon=False)
    save(fig, "01_monthly_revenue.png")

    # 2. categories and products ----------------------------------------------
    cat = done.groupby("category").agg(revenue=("net_revenue", "sum"), profit=("profit", "sum"))
    cat["margin"] = cat["profit"] / cat["revenue"]
    cat = cat.sort_values("profit", ascending=False)
    prod = done.groupby("product").agg(revenue=("net_revenue", "sum"), profit=("profit", "sum"))
    prod["margin"] = prod["profit"] / prod["revenue"]
    top_p = prod.sort_values("profit", ascending=False)
    top3_share = top_p["profit"].head(3).sum() / prod["profit"].sum()
    best_margin_cat, worst_margin_cat = cat["margin"].idxmax(), cat["margin"].idxmin()
    findings.append(
        f"**{cat.index[0]} earns the most profit** ({money(cat['profit'].iloc[0])}, {cat['profit'].iloc[0] / cat['profit'].sum():.0%} of total), "
        f"but **{best_margin_cat} has the best margin ({cat.loc[best_margin_cat, 'margin']:.0%})** and "
        f"{worst_margin_cat} the thinnest ({cat.loc[worst_margin_cat, 'margin']:.0%}). "
        f"The top 3 products ({', '.join(top_p.index[:3])}) generate {top3_share:.0%} of all profit.")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].barh(cat.index[::-1], cat["profit"][::-1], color=BLUE)
    for i, (p, m) in enumerate(zip(cat["profit"][::-1], cat["margin"][::-1])):
        axes[0].text(p, i, f"  {money(p)} ({m:.0%} margin)", va="center", fontsize=9)
    axes[0].set(title="Profit by category", xlim=(0, cat["profit"].max() * 1.45))
    axes[0].xaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
    tp = top_p.head(8)
    axes[1].barh(tp.index[::-1], tp["profit"][::-1], color=ORANGE)
    axes[1].set(title="Top 8 products by profit")
    axes[1].xaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
    save(fig, "02_category_product_profit.png")

    # 3. regions ---------------------------------------------------------------
    reg = done.groupby("region").agg(revenue=("net_revenue", "sum"), orders=("order_id", "count"),
                                     profit=("profit", "sum"))
    reg["aov"] = reg["revenue"] / reg["orders"]
    reg["margin"] = reg["profit"] / reg["revenue"]
    reg = reg.sort_values("revenue", ascending=False)
    low = reg["revenue"].idxmin()
    findings.append(
        f"**{reg.index[0]} leads on revenue ({money(reg['revenue'].iloc[0])}); {low} trails ({money(reg.loc[low, 'revenue'])}).** "
        f"Average order value is similar across regions ({money(reg['aov'].min())} to {money(reg['aov'].max())}), "
        f"so the gap is an order-volume gap, not a basket-size gap.")

    # 4. discounts -------------------------------------------------------------
    disc = done.groupby("discount").agg(orders=("order_id", "count"), qty=("quantity", "mean"),
                                        revenue=("net_revenue", "sum"), profit=("profit", "sum"))
    disc["margin"] = disc["profit"] / disc["revenue"]
    disc["profit_per_order"] = disc["profit"] / disc["orders"]
    deep = disc.loc[disc.index >= 0.20]
    deep_margin = deep["profit"].sum() / deep["revenue"].sum()
    deep_ppo = deep["profit"].sum() / deep["orders"].sum()
    full_margin, full_ppo = disc.loc[0.0, "margin"], disc.loc[0.0, "profit_per_order"]
    findings.append(
        f"**Discounts of 20% or more do not pay for themselves.** Margin falls from {full_margin:.0%} at full price to "
        f"{deep_margin:.0%}, and profit per order from {money(full_ppo)} to {money(deep_ppo)}, while average basket size "
        f"only moves from {disc.loc[0.0, 'qty']:.2f} to {deep['qty'].mean():.2f} units. "
        f"Deep discounts are applied to {deep['orders'].sum() / disc['orders'].sum():.0%} of completed orders.")

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar([f"{int(d * 100)}%" for d in disc.index], disc["profit_per_order"], color=BLUE)
    ax2 = ax.twinx()
    ax2.plot([f"{int(d * 100)}%" for d in disc.index], disc["margin"] * 100, color=ORANGE, marker="o")
    ax2.set(ylabel="Margin (%)")
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax.set(title="Discount level vs profit per order (bars) and margin (line)", xlabel="Discount", ylabel="Profit per order ($)")
    save(fig, "03_discount_impact.png")

    # 5. fulfilment ------------------------------------------------------------
    ship = df[df["ship_days"].notna()].groupby("region")["ship_days"].agg(["mean", lambda s: (s > 5).mean()])
    ship.columns = ["avg_days", "share_over_5"]
    ship = ship.sort_values("avg_days", ascending=False)
    slow, fast = ship.index[0], ship.index[-1]
    findings.append(
        f"**{slow} ships slowest: {ship.loc[slow, 'avg_days']:.1f} days on average and {ship.loc[slow, 'share_over_5']:.0%} of orders "
        f"take more than 5 days**, versus {ship.loc[fast, 'avg_days']:.1f} days in {fast}. "
        f"{'It is also the lowest-revenue region; this data cannot show that slow delivery is the cause. A first thing to test would be repeat-order rate by delivery time.' if slow == low else ''}".strip())

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar(reg.index, reg["revenue"], color=BLUE)
    axes[0].set(title="Net revenue by region")
    axes[0].yaxis.set_major_formatter(lambda v, _: f"${v / 1000:.0f}k")
    axes[1].bar(ship.index, ship["avg_days"], color=[RED if r == slow else GREY for r in ship.index])
    axes[1].set(title="Average days to ship", ylabel="Days")
    save(fig, "04_region_revenue_and_shipping.png")

    # 6. returns ---------------------------------------------------------------
    ret = df[df["order_status"].isin(["Completed", "Returned"])].groupby("category")["order_status"].apply(
        lambda s: (s == "Returned").mean()).sort_values(ascending=False)
    overall_ret = (df[df["order_status"].isin(["Completed", "Returned"])]["order_status"] == "Returned").mean()
    findings.append(
        f"**Return rate is {overall_ret:.1%} overall**, highest in {ret.index[0]} ({ret.iloc[0]:.1%}) "
        f"and lowest in {ret.index[-1]} ({ret.iloc[-1]:.1%}).")

    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.barh(ret.index[::-1], ret[::-1] * 100, color=ORANGE)
    ax.set(title="Return rate by category (%)")
    save(fig, "05_return_rate.png")

    # payment mix as a bonus fact
    pay = done["payment_method"].value_counts(normalize=True)
    findings.append(f"**{pay.index[0]} is the most-used payment method ({pay.iloc[0]:.0%} of completed orders).**")

    # write findings -----------------------------------------------------------
    body = ["# Key findings", "", "Computed by `src/analyze.py` from the cleaned (synthetic) data. Revenue means net revenue "
            "after discount on Completed orders.", ""]
    body += [f"{i}. {t.replace('**', '')}" for i, t in enumerate(findings, 1)]
    (REPORTS / "findings.md").write_text("\n".join(body) + "\n")
    print("\n".join(body))


if __name__ == "__main__":
    main()
