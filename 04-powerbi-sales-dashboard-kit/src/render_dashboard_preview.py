"""Render a static PREVIEW of dashboard page 1 with matplotlib.

This is NOT a Power BI screenshot. It draws the layout specified in docs/dashboard_spec.md from the same data, so a
reviewer can see what the finished report is meant to show.

Run:  python src/build_star_schema.py && python src/render_dashboard_preview.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from validate_kpis import kpis, load

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, GREY, INK = "#2F5D8A", "#E07A3F", "#C9D1D9", "#1B2631"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "font.size": 9})


def card(ax, title: str, value: str, sub: str = "", colour: str = INK) -> None:
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, fc="#F4F7FA", ec="#DDE3EA"))
    ax.text(0.08, 0.78, title, transform=ax.transAxes, fontsize=9, color="#52606D")
    ax.text(0.08, 0.38, value, transform=ax.transAxes, fontsize=22, fontweight="bold", color=colour)
    ax.text(0.08, 0.10, sub, transform=ax.transAxes, fontsize=8, color="#52606D")


def main() -> None:
    df = load()
    y24, y23 = df[df.year == 2024], df[df.year == 2023]
    k24, k23 = kpis(y24), kpis(y23)
    yoy = k24["Revenue"] / k23["Revenue"] - 1

    fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
    fig.text(0.04, 0.945, "Sales Performance", fontsize=20, fontweight="bold", color=INK)
    fig.text(0.04, 0.905, "Year = 2024   |   Region = All   |   Category = All     (preview rendered in Python from the project data)",
             fontsize=9, color="#52606D")

    gs = fig.add_gridspec(3, 5, left=0.04, right=0.96, top=0.86, bottom=0.07, hspace=0.45, wspace=0.25,
                          height_ratios=[0.75, 1.6, 1.6])
    cards = [("Revenue", f"${k24['Revenue'] / 1000:,.0f}K", "net of returns", INK),
             ("Gross margin %", f"{k24['Gross Margin %']:.1%}", f"profit ${k24['Gross Profit'] / 1000:,.0f}K", INK),
             ("Orders", f"{k24['Orders']:,.0f}", f"{k24['Active Customers']:,.0f} active customers", INK),
             ("Avg order value", f"${k24['Avg Order Value']:,.0f}", f"{k24['Units']:,.0f} units", INK),
             ("Revenue YoY", f"{yoy:+.1%}", f"vs ${k23['Revenue'] / 1000:,.0f}K in 2023", "#27AE60" if yoy >= .10 else "#F39C12")]
    for i, c in enumerate(cards):
        card(fig.add_subplot(gs[0, i]), *c)

    # monthly revenue vs last year
    ax = fig.add_subplot(gs[1:, :3])
    m24 = y24[y24.is_returned == 0].groupby("month_num")["net_revenue"].sum()
    m23 = y23[y23.is_returned == 0].groupby("month_num")["net_revenue"].sum()
    months = [pd.Timestamp(2024, m, 1).strftime("%b") for m in m24.index]
    ax.bar(months, m24 / 1000, color=BLUE, label="2024")
    ax.plot(months, m23 / 1000, color=ORANGE, marker="o", label="2023 (LY)")
    ax.set_title("Revenue 2024 vs last year ($K)", loc="left", fontweight="bold")
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="y", alpha=.25)

    # profit by category with margin label
    ax = fig.add_subplot(gs[1, 3:])
    cat = y24[y24.is_returned == 0].groupby("category").agg(rev=("net_revenue", "sum"), cost=("cost_amount", "sum"))
    cat["profit"] = cat.rev - cat.cost
    cat = cat.sort_values("profit")
    ax.barh(cat.index, cat.profit / 1000, color=BLUE)
    for i, (p, r) in enumerate(zip(cat.profit, cat.rev)):
        ax.text(p / 1000, i, f"  ${p / 1000:,.0f}K  ({p / r:.0%})", va="center", fontsize=8)
    ax.set_xlim(0, cat.profit.max() / 1000 * 1.5)
    ax.set_title("Gross profit by category (margin %)", loc="left", fontweight="bold")

    # revenue by segment
    ax = fig.add_subplot(gs[2, 3:])
    seg = y24[y24.is_returned == 0].groupby("segment")["net_revenue"].sum().sort_values(ascending=False)
    ax.pie(seg, labels=[f"{s} ({v / seg.sum():.0%})" for s, v in seg.items()], colors=[BLUE, ORANGE, GREY],
           startangle=90, wedgeprops=dict(width=0.38), textprops=dict(fontsize=8))
    ax.set_title("Revenue by customer segment", loc="left", fontweight="bold")

    out = ROOT / "docs" / "dashboard_preview.png"
    fig.savefig(out, dpi=130)
    print("saved", out)


if __name__ == "__main__":
    main()
