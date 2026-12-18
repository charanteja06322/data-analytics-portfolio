"""RFM customer segmentation, revenue concentration and cohort retention.

  R = days since last purchase      (lower is better)
  F = number of purchases           (higher is better)
  M = total spend                   (higher is better)

Outputs: data/customer_segments.csv, reports/segment_playbook.md, reports/figures/*.png

Run:  python src/generate_transactions.py && python src/rfm_analysis.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "reports" / "figures"

SEGMENT_ORDER = ["Champions", "Loyal Customers", "Potential Loyalists", "New Customers",
                 "At Risk", "Hibernating", "Lost"]
COLOURS = {"Champions": "#1B4F72", "Loyal Customers": "#2E86C1", "Potential Loyalists": "#85C1E9",
           "New Customers": "#48C9B0", "At Risk": "#E07A3F", "Hibernating": "#B2BABB", "Lost": "#7F8C8D"}
ACTIONS = {
    "Champions": "Reward and recruit: early access, referral programme. Do not discount - they already buy.",
    "Loyal Customers": "Grow basket: cross-sell and loyalty tiers; ask for reviews.",
    "Potential Loyalists": "Nudge a 3rd purchase: bundles and replenishment reminders.",
    "New Customers": "Onboarding series; aim for a 2nd order within 30 days.",
    "At Risk": "Priority win-back: personal outreach and a targeted offer - they were valuable and have gone quiet.",
    "Hibernating": "Low-cost reactivation email; stop spending if there is no response.",
    "Lost": "One last win-back/survey, then exclude from paid campaigns.",
}
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 12, "font.size": 10})


def quintile_score(s: pd.Series) -> pd.Series:
    """1-5 score by rank (ties broken by order, fine for continuous values like spend/recency)."""
    return pd.qcut(s.rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)


def build_rfm(tx: pd.DataFrame) -> pd.DataFrame:
    snapshot = tx["order_date"].max() + pd.Timedelta(days=1)
    rfm = tx.groupby("customer_id").agg(
        last_order=("order_date", "max"), frequency=("transaction_id", "count"), monetary=("order_value", "sum"))
    rfm["recency"] = (snapshot - rfm["last_order"]).dt.days
    rfm["R"] = 6 - quintile_score(rfm["recency"])               # most recent -> 5
    # Frequency has heavy ties (many 1-order customers): fixed bins keep identical customers in one score.
    rfm["F"] = pd.cut(rfm["frequency"], [0, 1, 2, 4, 7, np.inf], labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M"] = quintile_score(rfm["monetary"])
    r, f = rfm["R"], rfm["F"]
    rfm["segment"] = np.select(
        [(r >= 4) & (f >= 4), (r >= 4) & (f == 1), (r >= 3) & (f >= 3), (r >= 3) & (f <= 2),
         (r <= 2) & (f >= 3), (r == 2) & (f <= 2)],
        ["Champions", "New Customers", "Loyal Customers", "Potential Loyalists", "At Risk", "Hibernating"],
        default="Lost")
    return rfm.reset_index()


def cohort_retention(tx: pd.DataFrame, max_offset: int = 11) -> pd.DataFrame:
    t = tx.assign(month=tx["order_date"].dt.to_period("M"))
    first = t.groupby("customer_id")["month"].min().rename("cohort")
    t = t.join(first, on="customer_id")
    t["offset"] = (t["month"].dt.year - t["cohort"].dt.year) * 12 + (t["month"].dt.month - t["cohort"].dt.month)
    active = t.groupby(["cohort", "offset"])["customer_id"].nunique().unstack(fill_value=0)
    active = active.reindex(columns=range(max_offset + 1), fill_value=0)
    retention = active.div(active[0], axis=0) * 100
    last = t["month"].max()
    for c in retention.index:                          # cells that haven't happened yet are blank, not 0
        possible = (last.year - c.year) * 12 + (last.month - c.month)
        retention.loc[c, retention.columns > possible] = np.nan
    retention.index = retention.index.astype(str)
    return retention


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    tx = pd.read_csv(ROOT / "data" / "transactions.csv", parse_dates=["order_date"])
    rfm = build_rfm(tx)
    rfm.drop(columns="last_order").to_csv(ROOT / "data" / "customer_segments.csv", index=False)

    total_rev, n = rfm["monetary"].sum(), len(rfm)
    seg = rfm.groupby("segment").agg(customers=("customer_id", "count"), revenue=("monetary", "sum"),
                                     avg_recency_days=("recency", "mean"), avg_orders=("frequency", "mean"),
                                     avg_spend=("monetary", "mean")).reindex(SEGMENT_ORDER).dropna(how="all")
    seg["pct_customers"] = 100 * seg["customers"] / n
    seg["pct_revenue"] = 100 * seg["revenue"] / total_rev

    # revenue concentration
    ranked = rfm["monetary"].sort_values(ascending=False).to_numpy()
    top20 = ranked[: int(0.2 * n)].sum() / total_rev
    top10 = ranked[: int(0.1 * n)].sum() / total_rev
    one_time = (rfm["frequency"] == 1).mean()

    # --- chart 1: share of customers vs share of revenue
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    y = np.arange(len(seg))
    ax.barh(y - 0.2, seg["pct_customers"], 0.4, label="% of customers", color="#B2BABB")
    ax.barh(y + 0.2, seg["pct_revenue"], 0.4, label="% of revenue", color="#2F5D8A")
    ax.set_yticks(y, seg.index)
    ax.invert_yaxis()
    ax.set(title="Customer segments: share of customers vs share of revenue", xlabel="%")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "01_segment_share.png")
    plt.close(fig)

    # --- chart 2: frequency vs monetary coloured by segment
    fig, ax = plt.subplots(figsize=(8, 5))
    for s in SEGMENT_ORDER:
        d = rfm[rfm["segment"] == s]
        ax.scatter(d["frequency"] + np.random.default_rng(0).uniform(-0.2, 0.2, len(d)), d["monetary"],
                   s=10, alpha=0.55, color=COLOURS[s], label=s)
    ax.set(xscale="log", yscale="log", xlabel="Orders (log, jittered)", ylabel="Total spend $ (log)",
           title="Frequency vs spend by RFM segment")
    ax.legend(frameon=False, fontsize=8, markerscale=2)
    fig.tight_layout()
    fig.savefig(FIG / "02_frequency_vs_spend.png")
    plt.close(fig)

    # --- chart 3: cohort retention heat-map
    ret = cohort_retention(tx)
    fig, ax = plt.subplots(figsize=(11, 7.5))
    im = ax.imshow(ret.to_numpy(), cmap="Blues", vmin=0, vmax=60, aspect="auto")
    ax.set_xticks(range(ret.shape[1]), [f"M{i}" for i in ret.columns])
    ax.set_yticks(range(ret.shape[0]), ret.index)
    for i in range(ret.shape[0]):
        for j in range(ret.shape[1]):
            v = ret.iat[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=6.5, color="white" if v > 35 else "#1B2631")
    ax.set(title="Monthly cohort retention (% of cohort active N months after first purchase)",
           xlabel="Months since first purchase", ylabel="First-purchase month")
    fig.colorbar(im, ax=ax, shrink=0.7, label="% active")
    fig.tight_layout()
    fig.savefig(FIG / "03_cohort_retention.png")
    plt.close(fig)

    # --- chart 4: Pareto / Lorenz curve
    cum = np.cumsum(ranked) / total_rev
    fig, ax = plt.subplots(figsize=(6.5, 4.4))
    ax.plot(np.arange(1, n + 1) / n * 100, cum * 100, color="#2F5D8A")
    ax.plot([0, 100], [0, 100], "--", color="#B2BABB")
    ax.axvline(20, color="#E07A3F", lw=1)
    ax.annotate(f"Top 20% of customers\n= {top20:.0%} of revenue", (20, top20 * 100), (35, 45), arrowprops=dict(arrowstyle="->"))
    ax.set(title="Revenue concentration", xlabel="% of customers (best first)", ylabel="Cumulative % of revenue")
    fig.tight_layout()
    fig.savefig(FIG / "04_revenue_concentration.png")
    plt.close(fig)

    # --- playbook
    m1 = ret[1].dropna().mean()
    lines = ["# Segment playbook", "",
             f"{n:,} customers, {len(tx):,} orders, ${total_rev:,.0f} revenue. Recency is measured to the day after the last order.", "",
             "## Headline numbers", "",
             f"- Top 10% of customers generate **{top10:.0%}** of revenue; top 20% generate **{top20:.0%}**.",
             f"- **{one_time:.0%}** of customers have bought only once.",
             f"- On average **{m1:.0f}%** of a cohort buys again in the month after their first order.", "",
             "## Segments", "",
             "| Segment | Customers | % customers | % revenue | Avg days since last order | Avg orders | Avg spend | Recommended action |",
             "|---|---:|---:|---:|---:|---:|---:|---|"]
    for name, r in seg.iterrows():
        lines.append(f"| {name} | {r.customers:,.0f} | {r.pct_customers:.1f}% | {r.pct_revenue:.1f}% | {r.avg_recency_days:.0f} | "
                     f"{r.avg_orders:.1f} | ${r.avg_spend:,.0f} | {ACTIONS[name]} |")
    at_risk = seg.loc["At Risk"]
    lines += ["", "## Win-back candidates", "",
              f"**At Risk** customers are {at_risk.pct_customers:.1f}% of the base but hold {at_risk.pct_revenue:.1f}% of lifetime revenue "
              f"and have not ordered for {at_risk.avg_recency_days:.0f} days on average: customers who spent a fair amount and then stopped. They are a sensible group for a first win-back test, with a holdout group to measure the effect.", "",
              "## Method notes", "",
              "- R and M scores are quintiles by rank. F uses fixed bins (1, 2, 3-4, 5-7, 8+ orders) because many customers share the same count.",
              "- Segment rules are applied in order; see `build_rfm()` in `src/rfm_analysis.py`.",
              "- Data is synthetic; segment sizes illustrate the method, they are not market benchmarks."]
    (ROOT / "reports" / "segment_playbook.md").write_text("\n".join(lines).replace("**", "") + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
