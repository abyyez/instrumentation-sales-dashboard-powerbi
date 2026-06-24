"""
Render dashboard-preview images from the simulated data.
========================================================

Produces five PNGs — one per Power BI report page — styled to resemble the
finished report (navy bars, mauve accent, KPI cards). They are used as
preview thumbnails in the slide deck and the README, and as a visual target
when rebuilding the report in Power BI Desktop.

Output: ../docs/page1_executive.png ... page5_pipeline.png
(The pixel sizes match the placeholders in the deck so they swap in cleanly.)

Run:  python scripts/build_dashboard_images.py   (after generate_data.py)
"""

from __future__ import annotations

import os
import json

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager  # noqa: F401  (ensures default font is ready)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
DOCS = os.path.normpath(os.path.join(HERE, "..", "docs"))
os.makedirs(DOCS, exist_ok=True)

# --- palette (approximates the Power BI "Accessible Orchid" theme) ----------
NAVY = "#2E4A5B"
NAVY2 = "#42626F"
PINK = "#C77CA0"
TEXT = "#33414B"
MUTED = "#7C8A93"
GRID = "#E7EAEC"
PANEL_EDGE = "#E2E6E9"
DONUT = ["#2E4A5B", "#C77CA0", "#4E7081", "#9B5C7A", "#6E8A99", "#B98AA6",
         "#3E5C6E", "#D9A6BE", "#5A7B8B", "#86535F", "#7FA0AE", "#A56B86",
         "#43626F", "#C99FB3"]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": MUTED,
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "figure.dpi": 100,
})

# --------------------------------------------------------------------------
# Load & shape data
# --------------------------------------------------------------------------
def load():
    """Load the star schema and resolve descriptive attributes through the
    dimensions, exactly as the Power BI relationships would."""
    s = pd.read_csv(f"{DATA}/FactSales.csv")
    q = pd.read_csv(f"{DATA}/FactQuotation.csv")
    cust = pd.read_csv(f"{DATA}/DimCustomer.csv")
    rep = pd.read_csv(f"{DATA}/DimSalesRep.csv")
    prod = pd.read_csv(f"{DATA}/DimProduct.csv")
    date = pd.read_csv(f"{DATA}/DimDate.csv")[["DateKey", "Year", "MonthNum", "MonthShort"]]
    s = (s.merge(date, on="DateKey")
           .merge(cust[["CustomerKey", "CustomerName", "Industry", "Region", "CustomerType"]],
                  on="CustomerKey")
           .merge(prod[["ProductKey", "BusinessLine", "Category", "Brand"]], on="ProductKey"))
    s["FY"] = "FY" + s.Year.astype(str)
    q = q.merge(prod[["ProductKey", "BusinessLine"]], on="ProductKey")
    kpi = json.load(open(f"{DATA}/kpi_summary.json"))
    return s, q, cust, rep, kpi


def style_axis(ax, grid_axis="x"):
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0, labelsize=8)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)


def m_fmt(x, _=None):
    """Compact money: 12M, 1.5M, 500K, 0 — one decimal only when needed."""
    if x >= 1e6:
        return f"{x/1e6:.1f}M".replace(".0M", "M")
    if x >= 1e3:
        return f"{x/1e3:.0f}K"
    return f"{x:.0f}"


def m_fmt_dec(x, _=None):
    """Always one decimal in millions (for tight-range axes like monthly rev)."""
    return f"{x/1e6:.1f}M"


def title(ax_or_fig, text, x=0.5, y=0.97, size=16, ha="center", color=TEXT):
    ax_or_fig.text(x, y, text, ha=ha, va="top", fontsize=size, color=color,
                   weight="bold", transform=ax_or_fig.transFigure
                   if hasattr(ax_or_fig, "transFigure") else ax_or_fig.transAxes)


def panel_title(ax, text, size=11):
    ax.set_title(text, loc="left", fontsize=size, color=TEXT, weight="bold", pad=8)


def hbar(ax, labels, values, color=NAVY, value_fmt=m_fmt, label_size=8):
    y = np.arange(len(labels))[::-1]
    ax.barh(y, values, color=color, zorder=3, height=0.68)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=label_size)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(value_fmt))
    style_axis(ax, grid_axis="x")


# --------------------------------------------------------------------------
# PAGE 1 — Executive Overview  (1315 x 558)
# --------------------------------------------------------------------------
def page1(s, kpi):
    fig = plt.figure(figsize=(13.15, 5.58))
    fig.patch.set_facecolor("white")
    title(fig, "Executive Overview", y=0.985, size=17)

    cards = [
        (f"{kpi['revenue_fy2025_m']:.1f}M", "Total Revenue"),
        (f"{kpi['gross_margin_pct']:.2f}%", "Gross Margin %"),
        (f"{kpi['orders_fy2025']/1000:.1f}K", "Order Count"),
        (f"{kpi['yoy_growth_pct']:.2f}%", "YoY Growth %"),
    ]
    for i, (big, lab) in enumerate(cards):
        ax = fig.add_axes([0.06 + i * 0.235, 0.62, 0.20, 0.24])
        ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes,
                     fill=False, edgecolor=PANEL_EDGE, lw=1.2))
        ax.text(0.08, 0.62, big, fontsize=26, weight="bold", color=TEXT)
        ax.text(0.08, 0.24, lab, fontsize=11, color=MUTED)

    # Monthly line chart FY24 vs FY25
    ax1 = fig.add_axes([0.06, 0.12, 0.42, 0.40])
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    piv = s.groupby(["FY", "MonthNum"]).Revenue.sum().unstack(0).reindex(range(1, 13))
    ax1.plot(months, piv["FY2024"].values, color=NAVY, marker="o", ms=3, lw=2, label="FY2024")
    ax1.plot(months, piv["FY2025"].values, color=PINK, marker="o", ms=3, lw=2, label="FY2025")
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(m_fmt_dec))
    style_axis(ax1, grid_axis="y")
    ax1.tick_params(axis="x", labelsize=7.5)
    panel_title(ax1, "Monthly Revenue, FY2024 vs FY2025")
    ax1.legend(loc="upper left", frameon=False, fontsize=8, ncol=2)

    # Revenue by business line
    ax2 = fig.add_axes([0.58, 0.12, 0.38, 0.40])
    bl = s[s.FY == "FY2025"].groupby("BusinessLine").Revenue.sum().sort_values()
    hbar(ax2, bl.index.tolist(), bl.values, color=NAVY, label_size=8.5)
    panel_title(ax2, "Revenue by Business Line")

    fig.savefig(f"{DOCS}/page1_executive.png", dpi=100, facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# PAGE 2 — Lines and Products  (1314 x 725)
# --------------------------------------------------------------------------
def page2(s):
    fig = plt.figure(figsize=(13.14, 7.25))
    fig.patch.set_facecolor("white")
    title(fig, "Lines and Products", y=0.985, size=17)
    s25 = s[s.FY == "FY2025"]

    # combo: revenue bars + margin line by business line
    axc = fig.add_axes([0.06, 0.55, 0.33, 0.36])
    g = s25.groupby("BusinessLine").agg(Rev=("Revenue", "sum"), Cost=("Cost", "sum"))
    g["Margin"] = (g.Rev - g.Cost) / g.Rev * 100
    g = g.sort_values("Rev", ascending=False)
    x = np.arange(len(g))
    axc.bar(x, g.Rev.values, color=NAVY, width=0.6, zorder=3)
    axc.set_xticks(x)
    axc.set_xticklabels([b.replace(" ", "\n", 1) for b in g.index], fontsize=7.5)
    axc.yaxis.set_major_formatter(plt.FuncFormatter(m_fmt))
    style_axis(axc, grid_axis="y")
    axm = axc.twinx()
    axm.plot(x, g.Margin.values, color=PINK, marker="o", ms=4, lw=2, zorder=4)
    axm.set_ylim(0, 60)
    axm.set_yticks([0, 20, 40, 60])
    axm.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    for sp in ("top", "left"):
        axm.spines[sp].set_visible(False)
    axm.spines["right"].set_color(GRID)
    axm.tick_params(length=0, labelsize=8, colors=MUTED)
    panel_title(axc, "Revenue and Gross Margin by Business Line")

    # category bar
    axcat = fig.add_axes([0.60, 0.42, 0.36, 0.49])
    cat = s25.groupby("Category").Revenue.sum().sort_values()
    hbar(axcat, cat.index.tolist(), cat.values, color=NAVY, label_size=7.8)
    panel_title(axcat, "Revenue by Product Category")

    # brand donut
    axd = fig.add_axes([0.04, 0.06, 0.34, 0.34])
    br = s25.groupby("Brand").Revenue.sum().sort_values(ascending=False)
    wedges, _ = axd.pie(br.values, colors=[DONUT[i % len(DONUT)] for i in range(len(br))],
                        startangle=90, counterclock=False,
                        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=1.2))
    axd.set_aspect("equal")
    panel_title(axd, "Revenue by Brand")
    legend_labels = [f"{b}  ({v/br.sum()*100:.1f}%)" for b, v in br.items()]
    axd.legend(wedges, legend_labels, loc="center left", bbox_to_anchor=(1.05, 0.5),
               frameon=False, fontsize=8, ncol=2, columnspacing=1.0, handlelength=0.9)

    fig.savefig(f"{DOCS}/page2_lines_products.png", dpi=100, facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# PAGE 3 — Markets  (1313 x 728)
# --------------------------------------------------------------------------
def page3(s):
    fig = plt.figure(figsize=(13.13, 7.28))
    fig.patch.set_facecolor("white")
    title(fig, "Markets", y=0.985, size=17)
    s25 = s[s.FY == "FY2025"]

    axi = fig.add_axes([0.22, 0.46, 0.30, 0.45])
    ind = s25.groupby("Industry").Revenue.sum().sort_values()
    hbar(axi, [i if len(i) <= 28 else i[:27] + "…" for i in ind.index], ind.values,
         color=NAVY, label_size=8)
    panel_title(axi, "Revenue by Industry")

    axr = fig.add_axes([0.62, 0.52, 0.34, 0.39])
    reg = s25.groupby("Region").Revenue.sum().sort_values()
    hbar(axr, reg.index.tolist(), reg.values, color=NAVY, label_size=9)
    panel_title(axr, "Revenue by Region")

    axd = fig.add_axes([0.10, 0.05, 0.26, 0.26])
    ct = s25.groupby("CustomerType").Revenue.sum().reindex(["Existing", "New"])
    wedges, _ = axd.pie(ct.values, colors=[NAVY, PINK], startangle=90, counterclock=False,
                        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=1.2))
    axd.set_aspect("equal")
    panel_title(axd, "Revenue, New vs Existing Customers")
    axd.legend(wedges, [f"{k}  ({v/ct.sum()*100:.1f}%)" for k, v in ct.items()],
               loc="center left", bbox_to_anchor=(1.05, 0.5), frameon=False, fontsize=9)

    fig.savefig(f"{DOCS}/page3_markets.png", dpi=100, facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# PAGE 4 — Sales Team  (762 x 739)
# --------------------------------------------------------------------------
def page4(s, rep):
    fig = plt.figure(figsize=(7.62, 7.39))
    fig.patch.set_facecolor("white")
    title(fig, "Sales Team", y=0.985, size=16)
    s25 = s[s.FY == "FY2025"]

    axt = fig.add_axes([0.13, 0.58, 0.82, 0.32])
    rr = s25.groupby("SalesRepKey").Revenue.sum()
    r = rep.copy()
    r["Rev"] = r.SalesRepKey.map(rr).fillna(0)
    r = r.sort_values("Rev", ascending=False)
    x = np.arange(len(r))
    axt.bar(x - 0.2, r.AnnualTargetFY2025.values, width=0.4, color=NAVY, label="Target FY2025", zorder=3)
    axt.bar(x + 0.2, r.Rev.values, width=0.4, color=PINK, label="Total Revenue", zorder=3)
    axt.set_xticks(x)
    axt.set_xticklabels(r.SalesRep, fontsize=7.5, rotation=20, ha="right")
    axt.yaxis.set_major_formatter(plt.FuncFormatter(m_fmt))
    style_axis(axt, grid_axis="y")
    axt.legend(loc="upper right", frameon=False, fontsize=8)
    panel_title(axt, "Revenue vs Target by Sales Rep")

    axc = fig.add_axes([0.40, 0.07, 0.55, 0.42])
    cu = s25.groupby("CustomerName").Revenue.sum().sort_values().tail(10)
    hbar(axc, [c.replace(" Pte Ltd", "").replace(" Sdn Bhd", "")[:22] for c in cu.index],
         cu.values, color=NAVY, label_size=7.5,
         value_fmt=lambda x, _: f"{x/1e3:.0f}K")
    panel_title(axc, "Top 10 Customers by Revenue")

    fig.savefig(f"{DOCS}/page4_sales_team.png", dpi=100, facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------------------
# PAGE 5 — Pipeline  (672 x 739)
# --------------------------------------------------------------------------
def page5(q):
    fig = plt.figure(figsize=(6.72, 7.39))
    fig.patch.set_facecolor("white")
    title(fig, "Pipeline", y=0.985, size=16)

    axs = fig.add_axes([0.16, 0.58, 0.78, 0.32])
    st = q.groupby("Status").QuotedValue.sum().reindex(["Open", "Won", "Lost"])
    hbar(axs, st.index.tolist(), st.values, color=NAVY, label_size=9)
    panel_title(axs, "Quotation Pipeline by Status")

    axco = fig.add_axes([0.16, 0.08, 0.78, 0.38])
    won = q[q.Status == "Won"].groupby("BusinessLine").QuotedValue.sum()
    tot = q.groupby("BusinessLine").QuotedValue.sum()
    conv = (won / tot * 100).sort_values(ascending=False)
    x = np.arange(len(conv))
    axco.bar(x, conv.values, color=NAVY, width=0.6, zorder=3)
    axco.set_xticks(x)
    axco.set_xticklabels([b.replace(" ", "\n", 1) for b in conv.index], fontsize=7.5)
    axco.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    style_axis(axco, grid_axis="y")
    panel_title(axco, "Conversion Rate by Business Line")

    fig.savefig(f"{DOCS}/page5_pipeline.png", dpi=100, facecolor="white")
    plt.close(fig)


def main():
    s, q, cust, rep, kpi = load()
    page1(s, kpi)
    page2(s)
    page3(s)
    page4(s, rep)
    page5(q)
    print("Wrote 5 dashboard preview images to", DOCS)


if __name__ == "__main__":
    main()
