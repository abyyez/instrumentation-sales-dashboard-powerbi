"""
Build a viewable PDF of the sales-review deck directly from the simulated
data and the rendered dashboard previews.

The PowerPoint file (slides/Meridian_Instruments_FY2025_Sales_Review.pptx) is
the editable master; this PDF is a lightweight, always-in-sync companion so
the deck can be previewed straight from the repo (e.g. on GitHub) without
PowerPoint. All headline numbers are read from data/kpi_summary.json.

Run:  python scripts/build_pdf_deck.py   (after build_dashboard_images.py)
"""

from __future__ import annotations

import os
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
DOCS = os.path.join(ROOT, "docs")
SLIDES = os.path.join(ROOT, "slides")
kpi = json.load(open(os.path.join(ROOT, "data", "kpi_summary.json")))

NAVY = "#22384a"
NAVY_D = "#1a2c3a"
PINK = "#c77ca0"
TEXT = "#2f3a42"
MUTED = "#6f7d86"
LIGHT = "#aeb9c0"

plt.rcParams.update({"font.family": "DejaVu Sans"})
W, H = 13.333, 7.5  # 16:9


def new_page(pdf, facecolor="white"):
    fig = plt.figure(figsize=(W, H))
    fig.patch.set_facecolor(facecolor)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    return fig, ax


def footer(ax, page):
    ax.text(0.06, 0.04, "Meridian Group   |   FY2025 Sales Review   |   Simulated",
            fontsize=9, color=MUTED)
    ax.text(0.94, 0.04, str(page), fontsize=9, color=MUTED, ha="right")


def kicker(ax, text):
    ax.text(0.06, 0.90, text, fontsize=13, color=PINK, weight="bold")


def heading(ax, text, y=0.83):
    ax.text(0.06, y, text, fontsize=27, color=TEXT, weight="bold")


def save(pdf, fig):
    pdf.savefig(fig, facecolor=fig.get_facecolor()); plt.close(fig)


# --- 1. title ---------------------------------------------------------------
def title_slide(pdf):
    fig, ax = new_page(pdf, NAVY_D)
    ax.add_patch(plt.Rectangle((0.06, 0.52), 0.16, 0.012, color=PINK))
    ax.text(0.06, 0.62, "MERIDIAN INSTRUMENTS PTE LTD", fontsize=15,
            color=PINK, weight="bold")
    ax.text(0.06, 0.40, "FY2025 Annual\nSales Review", fontsize=52, color="white",
            weight="bold", linespacing=1.0, va="center")
    ax.text(0.06, 0.20, "Management Reporting Dashboard  |  Built in Microsoft Power BI",
            fontsize=14, color=LIGHT)
    ax.text(0.06, 0.13, "A simulated dataset for a fictional precision-instruments "
            "company — figures illustrative.", fontsize=11, color=MUTED)
    save(pdf, fig)


# --- 2. executive summary ---------------------------------------------------
def summary_slide(pdf):
    fig, ax = new_page(pdf)
    kicker(ax, "EXECUTIVE SUMMARY"); heading(ax, "The year in one view")
    tiles = [
        (f"${kpi['revenue_fy2025_m']:.2f}M", "Total revenue"),
        (f"+{kpi['yoy_growth_pct']:.1f}%", "Year-on-year growth"),
        (f"{kpi['gross_margin_pct']:.1f}%", "Blended gross margin"),
        (f"{kpi['orders_fy2025']:,}", "Orders fulfilled"),
        (f"{kpi['conversion_pct']:.1f}%", "Quote conversion (value)"),
        (f"+{kpi['nonsg_growth_pct']:.0f}%", "Growth outside Singapore"),
    ]
    x0, y0, dx, dy = 0.06, 0.50, 0.305, 0.20
    for i, (big, lab) in enumerate(tiles):
        cx, cy = x0 + (i % 3) * dx, y0 - (i // 3) * dy
        ax.add_patch(plt.Rectangle((cx, cy), 0.28, 0.16, fill=False,
                     edgecolor="#e2e6e9", lw=1.4))
        ax.text(cx + 0.02, cy + 0.105, big, fontsize=30, color=NAVY, weight="bold")
        ax.text(cx + 0.02, cy + 0.035, lab, fontsize=11.5, color=MUTED)
    ax.text(0.06, 0.085,
            f"Revenue grew {kpi['yoy_growth_pct']:.1f}% to SGD {kpi['revenue_fy2025_m']:.1f}M, "
            "led by the higher-margin Manufacturing and Calibration lines, with blended\nmargin "
            "held flat. Growth was volume-led, not discount-led.",
            fontsize=12, color=TEXT)
    footer(ax, 2); save(pdf, fig)


# --- 3-7. dashboard pages ---------------------------------------------------
def dashboard_slide(pdf, page_no, img, kick, title, caption):
    fig, ax = new_page(pdf)
    kicker(ax, kick); heading(ax, title, y=0.84)
    im = mpimg.imread(img)
    ih, iw = im.shape[0], im.shape[1]
    img_ar = iw / ih
    # available band (figure fractions) -> inches, then fit preserving aspect
    box_w, box_h = 0.86, 0.55
    avail_w, avail_h = box_w * W, box_h * H
    if avail_w / avail_h > img_ar:        # height-constrained
        h_in = avail_h; w_in = h_in * img_ar
    else:                                  # width-constrained
        w_in = avail_w; h_in = w_in / img_ar
    w_frac, h_frac = w_in / W, h_in / H
    bx = 0.07 + (box_w - w_frac) / 2
    by = 0.155 + (box_h - h_frac) / 2
    iax = fig.add_axes([bx, by, w_frac, h_frac]); iax.axis("off")
    iax.imshow(im, aspect="auto")
    iax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=iax.transAxes, fill=False,
                  edgecolor="#e7eaec", lw=1.0))
    ax.text(0.07, 0.105, caption, fontsize=12, color=TEXT)
    footer(ax, page_no); save(pdf, fig)


# --- 8. synthesis -----------------------------------------------------------
def synthesis_slide(pdf):
    fig, ax = new_page(pdf)
    kicker(ax, "SYNTHESIS"); heading(ax, "What the numbers tell us")
    cols = [
        ("Working well", PINK, [
            f"Revenue +{kpi['yoy_growth_pct']:.1f}% with margin held at {kpi['gross_margin_pct']:.1f}%",
            "Manufacturing (+27%) and Calibration (+21%) outpacing the company",
            f"Low concentration; healthy new-customer intake (~{kpi['new_customer_share_pct']:.0f}%)"]),
        ("Watch closely", "#d8973c", [
            f"Quote conversion at ~{kpi['conversion_pct']:.0f}% leaves revenue on the table",
            f"Distribution is {kpi['line_share_pct']['Product Distribution']:.0f}% of revenue at "
            f"only ~{kpi['line_margin_pct']['Product Distribution']:.0f}% margin",
            f"{kpi['reps_total'] - kpi['reps_beating_target']} of {kpi['reps_total']} reps below target"]),
        ("Response", NAVY, [
            "Tilt growth toward the high-margin service lines",
            "Treat conversion as the single biggest revenue lever",
            "Coach under-target reps; defend margin on distribution"]),
    ]
    import textwrap
    for i, (htxt, hc, items) in enumerate(cols):
        cx = 0.06 + i * 0.315
        ax.add_patch(plt.Rectangle((cx, 0.66), 0.27, 0.006, color=hc))
        ax.text(cx, 0.70, htxt, fontsize=15, color=hc, weight="bold")
        for j, it in enumerate(items):
            wrapped = textwrap.fill(it, width=32)
            ax.text(cx, 0.60 - j * 0.155, "•", fontsize=12, color=hc, va="top")
            ax.text(cx + 0.016, 0.60 - j * 0.155, wrapped, fontsize=11, color=TEXT,
                    va="top", linespacing=1.4)
    footer(ax, 8); save(pdf, fig)


# --- 9. priorities ----------------------------------------------------------
def priorities_slide(pdf):
    fig, ax = new_page(pdf)
    kicker(ax, "FY2026 PRIORITIES"); heading(ax, "Recommended actions for the year ahead")
    items = [
        ("1", "Scale the high-margin lines",
         "Add capacity in Manufacturing and Calibration; target +25% combined.", "Q1 – Q2"),
        ("2", "Make conversion the KPI",
         f"Standardise pipeline reviews and quote follow-up; a 3-point lift is "
         f"~SGD {kpi['conversion_3pt_value_m']:.1f}M.", "Q1"),
        ("3", "Grow the region",
         f"Deepen Malaysia and Indonesia on the back of +{kpi['nonsg_growth_pct']:.0f}% SEA growth.", "Q2 – Q3"),
        ("4", "Defend distribution margin",
         f"Tighten discounting on the {kpi['line_share_pct']['Product Distribution']:.0f}% of "
         "revenue that runs thin.", "Ongoing"),
        ("5", "Rebalance team and targets",
         "Coach the under-target reps; re-weight goals toward services.", "Q1"),
    ]
    y = 0.70
    for num, t, d, timing in items:
        ax.text(0.07, y, num, fontsize=20, color="white", weight="bold",
                ha="center", va="center",
                bbox=dict(boxstyle="circle,pad=0.45", fc=NAVY, ec="none"))
        ax.text(0.12, y + 0.018, t, fontsize=14.5, color=TEXT, weight="bold", va="center")
        ax.text(0.12, y - 0.028, d, fontsize=11, color=MUTED, va="center")
        ax.text(0.93, y, timing, fontsize=11.5, color=PINK, weight="bold",
                ha="right", va="center")
        y -= 0.125
    footer(ax, 9); save(pdf, fig)


# --- 10. appendix -----------------------------------------------------------
def appendix_slide(pdf):
    fig, ax = new_page(pdf)
    kicker(ax, "APPENDIX"); heading(ax, "Method, model and measures")
    ax.text(0.06, 0.72, "Data model — star schema", fontsize=14, color=NAVY, weight="bold")
    ax.text(0.06, 0.665, "Two fact tables (Sales, Quotation) surrounded by four dimensions\n"
            "(Date, Customer, Product, Sales Rep), joined one-to-many on their keys.",
            fontsize=11.5, color=TEXT)
    ax.text(0.06, 0.52, "Key DAX measures", fontsize=14, color=NAVY, weight="bold")
    measures = [
        "Total Revenue   = SUM ( FactSales[Revenue] )",
        "Gross Margin %  = DIVIDE ( [Gross Profit], [Total Revenue] )",
        "YoY Growth %    = DIVIDE ( [Total Revenue] - [Revenue PY], [Revenue PY] )",
        "Conversion %    = DIVIDE ( [Won Value], [Total Quoted] )",
    ]
    for i, m in enumerate(measures):
        ax.text(0.06, 0.47 - i * 0.045, m, fontsize=11, color=TEXT,
                family="DejaVu Sans Mono")
    ax.text(0.06, 0.235, "Approach", fontsize=14, color=NAVY, weight="bold")
    ax.text(0.06, 0.10,
            "Company structure (business lines, brands, categories, industries) is entirely "
            "fictional. Sales and quotation data are\nsimulated to realistic SME targets with "
            "seasonality and order-level noise, then loaded and shaped in Power Query, modelled\n"
            "as a star schema with DAX measures, and presented across five interactive report "
            "pages. Fully reproducible from the\nsupplied Python script and Excel source — dataset "
            "is simulated for this portfolio project.",
            fontsize=11.3, color=TEXT)
    footer(ax, 10); save(pdf, fig)


def main():
    out = os.path.join(SLIDES, "Meridian_Instruments_FY2025_Sales_Review.pdf")
    with PdfPages(out) as pdf:
        title_slide(pdf)
        summary_slide(pdf)
        dashboard_slide(pdf, 3, f"{DOCS}/page1_executive.png", "LIVE DASHBOARD — PAGE 1",
                        "Executive overview",
                        "Every month of FY2025 sat above FY2024. Product Distribution drives "
                        "volume while the smaller service lines carry the margin.")
        dashboard_slide(pdf, 4, f"{DOCS}/page2_lines_products.png", "LIVE DASHBOARD — PAGE 2",
                        "Business lines and products",
                        "Distribution is the largest line but the thinnest margin (~27%); "
                        "Calibration and Manufacturing are far more profitable (~50%). Temperature leads.")
        dashboard_slide(pdf, 5, f"{DOCS}/page3_markets.png", "LIVE DASHBOARD — PAGE 3",
                        "Markets served",
                        "Demand spans 12 industries led by Semiconductor and Pharma. Singapore is "
                        f"~{kpi['singapore_share_pct']:.0f}% of revenue; the rest of SEA grows fastest.")
        dashboard_slide(pdf, 6, f"{DOCS}/page4_sales_team.png", "LIVE DASHBOARD — PAGE 4",
                        "Sales team performance",
                        f"{kpi['reps_beating_target']} of {kpi['reps_total']} reps met or beat target, "
                        f"led by {kpi['top_rep']}. Top-10 customers are only "
                        f"~{kpi['top10_customer_share_pct']:.0f}% of revenue.")
        dashboard_slide(pdf, 7, f"{DOCS}/page5_pipeline.png", "LIVE DASHBOARD — PAGE 5",
                        "Pipeline and conversion",
                        f"Quote-to-order conversion is ~{kpi['conversion_pct']:.0f}% by value. "
                        "Win rates are even across lines (27-31%), so the lever is quoting discipline.")
        synthesis_slide(pdf)
        priorities_slide(pdf)
        appendix_slide(pdf)
    print("Wrote PDF deck:", out)


if __name__ == "__main__":
    main()
