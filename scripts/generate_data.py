"""
Meridian Instruments — Sales data simulator
===========================================

Generates a realistic, fully-simulated sales & quotation dataset for a
fictional precision-instruments company ("Meridian Instruments Pte Ltd").

The output is a clean star schema:

    DimDate, DimCustomer, DimProduct, DimSalesRep   (dimensions)
    FactSales, FactQuotation                        (facts)

written to ../data as both CSV files and a single Excel workbook
(`MeridianInstruments_SalesData.xlsx`) that is used as the Power BI source.

Everything is deterministic (fixed RNG seed) so the dataset is reproducible.
All companies, brands, customers and people are invented for this portfolio
project; any resemblance to real organisations is coincidental.

Run:  python scripts/generate_data.py
"""

from __future__ import annotations

import json
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# 0. Configuration
# --------------------------------------------------------------------------
SEED = 2025
rng = np.random.default_rng(SEED)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(HERE, "..", "data"))
os.makedirs(DATA_DIR, exist_ok=True)

COMPANY = "Meridian Instruments Pte Ltd"
CURRENCY = "SGD"

FISCAL_YEARS = {"FY2024": 2024, "FY2025": 2025}     # FY == calendar year here

# Per-(fiscal year, business line) revenue targets, in SGD.
# These are the numbers the whole simulation is calibrated to; the YoY story
# (company +15.9%, Manufacturing +27%, Calibration +21%) falls out of them.
LINE_REVENUE = {
    #               FY2024        FY2025
    "Product Distribution": (6_027_000, 6_750_000),   # +12%  – largest, thin margin
    "Manufacturing":        (1_937_000, 2_460_000),   # +27%  – fast & profitable
    "Calibration":          (1_521_000, 1_840_000),   # +21%  – fast & profitable
    "Maintenance & Repair": (1_118_000, 1_230_000),   # +10%  – steady services
}

# Blended gross margin by line (cost = revenue * (1 - margin), with light noise).
LINE_MARGIN = {
    "Product Distribution": 0.27,
    "Manufacturing":        0.52,
    "Calibration":          0.50,
    "Maintenance & Repair": 0.43,
}

# Approx number of sales orders per fiscal year (drives average order value).
ORDERS_PER_FY = {"FY2024": 2_760, "FY2025": 3_200}

# Month seasonality (Jan..Dec): Lunar-New-Year dip in Feb, ramp into Q4.
MONTH_SEASONALITY = np.array(
    [0.85, 0.78, 0.95, 0.98, 1.00, 1.02, 0.96, 1.00, 1.05, 1.08, 1.12, 1.18]
)

# Region revenue mix per FY (Singapore core; rest-of-SEA grows fast: +41%).
REGION_SHARE = {
    #              FY2024  FY2025
    "Singapore":   (0.704, 0.640),
    "Malaysia":    (0.150, 0.170),
    "Indonesia":   (0.070, 0.085),
    "Philippines": (0.035, 0.050),
    "Vietnam":     (0.025, 0.035),
    "Thailand":    (0.016, 0.020),
}
REGION_COUNTRY = {
    "Singapore": "Singapore", "Malaysia": "Malaysia", "Indonesia": "Indonesia",
    "Philippines": "Philippines", "Vietnam": "Vietnam", "Thailand": "Thailand",
}

# Industries served (12), with revenue weights (Pharma & Life Sciences leads).
INDUSTRY_WEIGHTS = {
    "Pharmaceutical & Life Sciences": 0.165,
    "Semiconductor & Electronics":    0.150,
    "HVACR / Building Management":    0.130,
    "Data Centre / Facility Mgmt":    0.095,
    "Marine & Offshore":              0.085,
    "Oil & Gas / Petrochemical":      0.080,
    "Logistics / Warehousing":        0.070,
    "F&B / Hospitality":              0.060,
    "Laboratories":                   0.055,
    "Aerospace":                      0.045,
    "Healthcare":                     0.035,
    "Others":                         0.030,
}

# Sales team. (rev_weight = share of company revenue; target = FY2025 quota.)
# Four reps beat target, three fall short — matches the deck narrative.
SALES_REPS = [
    # name,            region,        rev_weight, annual_target_fy2025
    ("Wei Jie Ong",    "Singapore",   0.258,      1_750_000),   # top performer
    ("Siti Rahman",    "Malaysia",    0.168,      1_500_000),   # beat
    ("Daniel Lim",     "Singapore",   0.164,      1_950_000),   # ~meets
    ("Aisha Karim",    "Indonesia",   0.102,        950_000),   # beat
    ("Marcus Tan",     "Singapore",   0.107,      2_050_000),   # below
    ("Priya Nair",     "Singapore",   0.107,      1_850_000),   # below
    ("Kelvin Goh",     "Malaysia",    0.094,      1_300_000),   # below
]

# Product catalogue ----------------------------------------------------------
# Brands: two in-house brands lead; the rest are invented OEM lines Meridian
# distributes. (No real manufacturer names are used.)
HOUSE_BRANDS = ["Meridian Sensing", "Meridian Service"]
OEM_BRANDS = [
    "Veritherm", "Caldera Metrology", "FlowMetrix", "Aeroline",
    "Sensorra", "Pyrolux", "Hydrosense", "GasGuardia",
    "Metricon", "Thermaq", "Datalux",
]

# Categories grouped by the business line that sells them.
LINE_CATEGORIES = {
    "Product Distribution": [
        "Temperature", "Flow & Level", "Environment", "Air Flow",
        "Indoor Air Quality (IAQ)", "Recorder & Datalogger",
        "Ex-Proof / Intrinsically Safe", "Pressure", "Humidity",
        "Portable Instruments",
    ],
    "Manufacturing": ["Calibrator", "Recorder & Datalogger"],
    "Calibration": ["Calibration Service", "Calibrator"],
    "Maintenance & Repair": ["Service Contract", "Repair Service"],
}

# Relative weight of each category *within its line* (controls the category bar).
CATEGORY_WEIGHTS = {
    "Temperature": 2.8, "Flow & Level": 1.7, "Environment": 1.5, "Air Flow": 1.3,
    "Indoor Air Quality (IAQ)": 1.0, "Recorder & Datalogger": 1.0,
    "Ex-Proof / Intrinsically Safe": 0.9, "Pressure": 0.7, "Humidity": 0.5,
    "Portable Instruments": 0.4,
    "Calibrator": 1.6, "Calibration Service": 2.2,
    "Service Contract": 1.4, "Repair Service": 0.9,
}

N_CUSTOMERS = 360
N_PRODUCTS = 140

# --------------------------------------------------------------------------
# 1. DimDate
# --------------------------------------------------------------------------
def build_dim_date() -> pd.DataFrame:
    start, end = date(2024, 1, 1), date(2025, 12, 31)
    days = (end - start).days + 1
    rows = []
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    for i in range(days):
        d = start + timedelta(days=i)
        rows.append({
            "DateKey": int(d.strftime("%Y%m%d")),
            "Date": d.isoformat(),
            "Year": d.year,
            "FY": f"FY{d.year}",
            "Quarter": f"Q{(d.month - 1)//3 + 1}",
            "MonthNum": d.month,
            "MonthName": month_names[d.month - 1],
            "MonthShort": month_names[d.month - 1][:3],
            "MonthYear": f"{month_names[d.month-1][:3]} {d.year}",
            "Day": d.day,
            "WeekdayName": d.strftime("%A"),
            "IsWeekend": d.weekday() >= 5,
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 2. DimSalesRep
# --------------------------------------------------------------------------
def build_dim_salesrep() -> pd.DataFrame:
    rows = []
    for i, (name, region, w, target) in enumerate(SALES_REPS, start=1):
        rows.append({
            "SalesRepKey": i,
            "SalesRep": name,
            "Team": "Field Sales",
            "BaseRegion": region,
            "AnnualTargetFY2025": target,
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 3. DimCustomer
# --------------------------------------------------------------------------
_CUST_PREFIX = [
    "Apex", "Vanguard", "Horizon", "Stellar", "Lumen", "Synergy", "Cardinal",
    "Pinnacle", "Summit", "Orion", "Vertex", "Nimbus", "Catalyst", "Beacon",
    "Quantum", "Atlas", "Helix", "Equinox", "Polaris", "Zenith", "Crest",
    "Meridian Bay", "Sentinel", "Fortress", "Keystone", "Trident", "Anchor",
    "Brightline", "Cascade", "Delta Prime", "Emerald", "Frontier", "Granite",
]
_CUST_MID = [
    "Technologies", "Engineering", "Systems", "Controls", "Industries",
    "Solutions", "Instruments", "Laboratories", "Petrochem", "Aero",
    "Pharma", "Semiconductor", "Facilities", "Marine", "Logistics",
    "Diagnostics", "Process", "Automation", "Energy", "Manufacturing",
]
_SUFFIX_BY_REGION = {
    "Singapore": "Pte Ltd", "Malaysia": "Sdn Bhd", "Indonesia": "PT",
    "Philippines": "Inc", "Vietnam": "Co Ltd", "Thailand": "Co Ltd",
}


def build_dim_customer() -> pd.DataFrame:
    regions = list(REGION_SHARE.keys())
    # Region mix of the *customer base* roughly tracks FY2025 revenue mix.
    region_p = np.array([REGION_SHARE[r][1] for r in regions])
    region_p = region_p / region_p.sum()
    industries = list(INDUSTRY_WEIGHTS.keys())
    industry_p = np.array(list(INDUSTRY_WEIGHTS.values()))
    industry_p = industry_p / industry_p.sum()

    used = set()
    rows = []
    for k in range(1, N_CUSTOMERS + 1):
        region = rng.choice(regions, p=region_p)
        industry = rng.choice(industries, p=industry_p)
        # Build a unique, plausible company name.
        for _ in range(50):
            name = f"{rng.choice(_CUST_PREFIX)} {rng.choice(_CUST_MID)} {_SUFFIX_BY_REGION[region]}"
            if name not in used:
                used.add(name)
                break
        # ~12% of customers were acquired in FY2025 ("New"); rest are "Existing".
        acquired_fy = "FY2025" if rng.random() < 0.12 else "FY2024"
        # Account-size weight (lognormal) so a handful of key accounts carry
        # more revenue — gives a realistic, mild concentration (top-10 ~13%).
        size_weight = float(rng.lognormal(mean=0.0, sigma=0.72))
        rows.append({
            "CustomerKey": k,
            "CustomerName": name,
            "Industry": industry,
            "Region": region,
            "Country": REGION_COUNTRY[region],
            "AcquisitionFY": acquired_fy,
            "CustomerType": "New" if acquired_fy == "FY2025" else "Existing",
            "SizeWeight": round(size_weight, 4),
        })
    df = pd.DataFrame(rows)
    return df


# --------------------------------------------------------------------------
# 4. DimProduct
# --------------------------------------------------------------------------
def build_dim_product() -> pd.DataFrame:
    rows = []
    key = 0
    # Distribute N_PRODUCTS across (line, category) pairs by category weight.
    pairs = []
    for line, cats in LINE_CATEGORIES.items():
        for c in cats:
            pairs.append((line, c, CATEGORY_WEIGHTS[c]))
    wsum = sum(w for *_, w in pairs)
    for line, cat, w in pairs:
        n = max(2, round(N_PRODUCTS * w / wsum))
        for _ in range(n):
            key += 1
            # Brand assignment: services use the in-house service brand,
            # manufacturing leans on the in-house sensing brand, distribution
            # spreads across OEM lines.
            if line in ("Calibration", "Maintenance & Repair"):
                brand = "Meridian Service"
            elif line == "Manufacturing":
                brand = "Meridian Sensing" if rng.random() < 0.7 else rng.choice(OEM_BRANDS)
            else:  # Product Distribution
                brand = (rng.choice(OEM_BRANDS) if rng.random() < 0.78
                         else "Meridian Sensing")
            rows.append({
                "ProductKey": key,
                "ProductName": f"{brand.split()[0]} {cat.split()[0]} {1000 + key}",
                "Category": cat,
                "Brand": brand,
                "BusinessLine": line,
            })
    df = pd.DataFrame(rows)
    return df


# --------------------------------------------------------------------------
# 5. FactSales
# --------------------------------------------------------------------------
def _weighted_choice_indices(n, weights, size):
    p = np.asarray(weights, dtype=float)
    p = p / p.sum()
    return rng.choice(n, size=size, p=p)


def build_fact_sales(dim_date, dim_customer, dim_product, dim_rep):
    # Pre-compute per-FY month weights and per-line product pools.
    month_p = MONTH_SEASONALITY / MONTH_SEASONALITY.sum()

    prod_by_line = {ln: dim_product[dim_product.BusinessLine == ln]
                    for ln in LINE_REVENUE}
    # Category weight per product (for picking within a line).
    prod_catw = {ln: df.Category.map(CATEGORY_WEIGHTS).to_numpy()
                 for ln, df in prod_by_line.items()}

    cust = dim_customer.reset_index(drop=True)
    cust_region = cust.Region.to_numpy()
    cust_acqfy = cust.AcquisitionFY.to_numpy()
    cust_size = cust.SizeWeight.to_numpy()
    cust_keys_all = cust.CustomerKey.to_numpy()

    rep_idx = dim_rep.SalesRepKey.to_numpy()
    rep_region = dim_rep.BaseRegion.to_numpy()
    rep_weight = np.array([w for *_, w, _ in SALES_REPS])

    records = []
    order_seq = 0

    for fy, year in FISCAL_YEARS.items():
        fy_i = 0 if fy == "FY2024" else 1
        n_orders_fy = ORDERS_PER_FY[fy]

        # Split orders across lines proportional to that line's FY revenue
        # (so average order value is similar across lines).
        line_rev = {ln: LINE_REVENUE[ln][fy_i] for ln in LINE_REVENUE}
        tot_rev = sum(line_rev.values())
        line_orders = {ln: max(1, round(n_orders_fy * line_rev[ln] / tot_rev))
                       for ln in LINE_REVENUE}

        # Region sampling weights for this FY.
        regions = list(REGION_SHARE.keys())
        region_w = np.array([REGION_SHARE[r][fy_i] for r in regions])
        region_w = region_w / region_w.sum()

        for line, n_line in line_orders.items():
            pool = prod_by_line[line]
            pool_keys = pool.ProductKey.to_numpy()
            pool_cat = pool.Category.to_numpy()
            pool_brand = pool.Brand.to_numpy()
            pool_w = prod_catw[line]

            # --- choose products for each order line
            pchoice = _weighted_choice_indices(len(pool_keys), pool_w, n_line)

            # --- choose months (seasonality)
            months = rng.choice(np.arange(1, 13), size=n_line, p=month_p)
            days = rng.integers(1, 28, size=n_line)

            # --- choose region for each order, then a customer in that region
            order_region = rng.choice(regions, size=n_line, p=region_w)

            # --- base order amount: line-specific lognormal
            mu = {"Product Distribution": 8.05, "Manufacturing": 8.35,
                  "Calibration": 7.7, "Maintenance & Repair": 7.5}[line]
            sigma = 0.7
            base_amt = rng.lognormal(mean=mu, sigma=sigma, size=n_line)
            # scale base amounts so the line hits its FY revenue target exactly
            base_amt *= line_rev[line] / base_amt.sum()

            for j in range(n_line):
                order_seq += 1
                reg = order_region[j]

                # Customer must already exist in the order's FY: a customer
                # acquired in FY2025 has no FY2024 sales. Within the eligible
                # pool, pick by account size so key accounts recur.
                if fy == "FY2024":
                    cand = np.where((cust_region == reg) & (cust_acqfy == "FY2024"))[0]
                else:
                    cand = np.where(cust_region == reg)[0]
                if len(cand) == 0:
                    cand = np.where(cust_region == reg)[0]
                if len(cand) == 0:
                    cand = np.arange(len(cust))
                p = cust_size[cand]
                p = p / p.sum()
                ci = int(rng.choice(cand, p=p))
                customer_key = int(cust_keys_all[ci])

                # Sales rep: prefer reps based in the order's region, weighted.
                same = rep_region == reg
                w = rep_weight * np.where(same, 3.0, 1.0)
                w = w / w.sum()
                rkey = int(rng.choice(rep_idx, p=w))

                revenue = float(base_amt[j])
                margin = LINE_MARGIN[line] * rng.normal(1.0, 0.06)
                margin = min(0.85, max(0.05, margin))
                cost = revenue * (1 - margin)
                qty = int(max(1, rng.poisson(3) + 1))
                dk = int(f"{year}{months[j]:02d}{days[j]:02d}")

                records.append({
                    "OrderID": f"SO{year}-{order_seq:05d}",
                    "DateKey": dk,
                    "CustomerKey": customer_key,
                    "ProductKey": int(pool_keys[pchoice[j]]),
                    "SalesRepKey": rkey,
                    "BusinessLine": line,
                    "Category": pool_cat[pchoice[j]],
                    "Brand": pool_brand[pchoice[j]],
                    "Quantity": qty,
                    "Revenue": round(revenue, 2),
                    "Cost": round(cost, 2),
                    "GrossProfit": round(revenue - cost, 2),
                    "FY": fy,
                })

    df = pd.DataFrame(records)

    # ---- Nudge per-rep revenue toward the intended team story by reassigning
    #      a fraction of orders. We do this only for FY2025 (the review year).
    df = _rebalance_reps_fy2025(df, dim_rep)
    return df


def _rebalance_reps_fy2025(df, dim_rep):
    """Reassign FY2025 orders so each rep lands near their intended revenue
    share, producing the '4 of 7 beat target' picture without distorting any
    other dimension (region/customer/product are untouched)."""
    target_share = {name: w for name, _, w, _ in SALES_REPS}
    key_by_name = dict(zip(dim_rep.SalesRep, dim_rep.SalesRepKey))
    name_by_key = dict(zip(dim_rep.SalesRepKey, dim_rep.SalesRep))

    fy = df[df.FY == "FY2025"].copy()
    total = fy.Revenue.sum()
    want = {k: target_share[name_by_key[k]] * total for k in name_by_key}

    # Greedy: sort orders, then hand them out to whichever rep is furthest
    # below their target. Deterministic given the fixed order of rows.
    keys = list(name_by_key)
    running = {k: 0.0 for k in keys}
    new_assign = np.empty(len(fy), dtype=int)
    revs = fy.Revenue.to_numpy()
    order = np.argsort(-revs)  # biggest first
    for pos in order:
        # rep with largest remaining gap (want - running)
        k = max(keys, key=lambda kk: want[kk] - running[kk])
        new_assign[pos] = k
        running[k] += revs[pos]
    fy["SalesRepKey"] = new_assign
    df.loc[df.FY == "FY2025", "SalesRepKey"] = fy["SalesRepKey"].values
    return df


# --------------------------------------------------------------------------
# 6. FactQuotation
# --------------------------------------------------------------------------
def build_fact_quotation(fact_sales, dim_customer, dim_product, dim_rep):
    """Quotation pipeline for FY2025. Won value ~= realised FY2025 sales per
    line; total quoted is sized so each line's win-rate lands in 27-31% and
    the blended value conversion is ~29%."""
    win_rate = {
        "Manufacturing": 0.31,
        "Product Distribution": 0.295,
        "Maintenance & Repair": 0.285,
        "Calibration": 0.27,
    }
    fy25 = fact_sales[fact_sales.FY == "FY2025"]
    line_won = fy25.groupby("BusinessLine").Revenue.sum().to_dict()

    cust = dim_customer
    prod_by_line = {ln: dim_product[dim_product.BusinessLine == ln].ProductKey.to_numpy()
                    for ln in LINE_REVENUE}
    rep_keys = dim_rep.SalesRepKey.to_numpy()

    month_p = MONTH_SEASONALITY / MONTH_SEASONALITY.sum()
    records = []
    qseq = 0
    for line, won_value in line_won.items():
        wr = win_rate[line]
        total_quote_value = won_value / wr
        lost_open_value = total_quote_value - won_value
        lost_value = lost_open_value * 0.62
        open_value = lost_open_value * 0.38

        for status, target_val in [("Won", won_value), ("Lost", lost_value),
                                   ("Open", open_value)]:
            # average quote a touch larger than average order
            avg = 5500 if line == "Product Distribution" else 7000
            n = max(1, int(round(target_val / avg)))
            vals = rng.lognormal(mean=np.log(avg) - 0.18, sigma=0.6, size=n)
            vals *= target_val / vals.sum()
            months = rng.choice(np.arange(1, 13), size=n, p=month_p)
            days = rng.integers(1, 28, size=n)
            cust_keys = rng.choice(cust.CustomerKey.to_numpy(), size=n)
            prod_keys = rng.choice(prod_by_line[line], size=n)
            rkeys = rng.choice(rep_keys, size=n)
            for i in range(n):
                qseq += 1
                records.append({
                    "QuoteID": f"QT2025-{qseq:05d}",
                    "DateKey": int(f"2025{months[i]:02d}{days[i]:02d}"),
                    "CustomerKey": int(cust_keys[i]),
                    "ProductKey": int(prod_keys[i]),
                    "SalesRepKey": int(rkeys[i]),
                    "BusinessLine": line,
                    "Status": status,
                    "QuotedValue": round(float(vals[i]), 2),
                    "FY": "FY2025",
                })
    return pd.DataFrame(records)


# --------------------------------------------------------------------------
# 7. KPI summary (used to keep the slide deck & README in sync with the data)
# --------------------------------------------------------------------------
def summarise(fact_sales, fact_quote, dim_customer, dim_rep):
    s = fact_sales
    by_fy = s.groupby("FY").agg(Revenue=("Revenue", "sum"),
                                Cost=("Cost", "sum"),
                                Orders=("OrderID", "nunique")).reset_index()
    rev = dict(zip(by_fy.FY, by_fy.Revenue))
    cost = dict(zip(by_fy.FY, by_fy.Cost))
    orders = dict(zip(by_fy.FY, by_fy.Orders))

    fy25 = s[s.FY == "FY2025"]
    fy24 = s[s.FY == "FY2024"]
    gm = (rev["FY2025"] - cost["FY2025"]) / rev["FY2025"]
    yoy = rev["FY2025"] / rev["FY2024"] - 1

    # region
    reg25 = fy25.merge(dim_customer[["CustomerKey", "Region", "CustomerType", "Industry"]],
                       on="CustomerKey")
    reg24 = fy24.merge(dim_customer[["CustomerKey", "Region"]], on="CustomerKey")
    sg_share = reg25[reg25.Region == "Singapore"].Revenue.sum() / rev["FY2025"]
    nonsg25 = reg25[reg25.Region != "Singapore"].Revenue.sum()
    nonsg24 = reg24[reg24.Region != "Singapore"].Revenue.sum()
    nonsg_growth = nonsg25 / nonsg24 - 1
    new_share = reg25[reg25.CustomerType == "New"].Revenue.sum() / rev["FY2025"]

    # line detail
    line = s.groupby(["BusinessLine", "FY"]).Revenue.sum().unstack().fillna(0)
    line_margin = (fy25.groupby("BusinessLine").apply(
        lambda d: (d.Revenue.sum() - d.Cost.sum()) / d.Revenue.sum())).to_dict()
    line_yoy = (line["FY2025"] / line["FY2024"] - 1).to_dict()
    line_share = (line["FY2025"] / line["FY2025"].sum()).to_dict()

    # conversion
    won = fact_quote[fact_quote.Status == "Won"].QuotedValue.sum()
    quoted = fact_quote.QuotedValue.sum()
    conv = won / quoted

    # reps
    rep_rev = fy25.groupby("SalesRepKey").Revenue.sum()
    rep = dim_rep.copy()
    rep["RevenueFY2025"] = rep.SalesRepKey.map(rep_rev).fillna(0)
    rep["Attainment"] = rep.RevenueFY2025 / rep.AnnualTargetFY2025
    rep_beat = int((rep.Attainment >= 1.0).sum())
    top_rep = rep.sort_values("RevenueFY2025", ascending=False).iloc[0]

    # top-10 customers concentration
    cust_rev = fy25.groupby("CustomerKey").Revenue.sum().sort_values(ascending=False)
    top10_share = cust_rev.head(10).sum() / rev["FY2025"]

    summary = {
        "company": COMPANY,
        "currency": CURRENCY,
        "revenue_fy2025": round(rev["FY2025"]),
        "revenue_fy2024": round(rev["FY2024"]),
        "revenue_fy2025_m": round(rev["FY2025"] / 1e6, 2),
        "yoy_growth_pct": round(yoy * 100, 1),
        "gross_margin_pct": round(gm * 100, 1),
        "orders_fy2025": int(orders["FY2025"]),
        "conversion_pct": round(conv * 100, 1),
        "singapore_share_pct": round(sg_share * 100, 1),
        "nonsg_growth_pct": round(nonsg_growth * 100, 1),
        "new_customer_share_pct": round(new_share * 100, 1),
        "reps_beating_target": rep_beat,
        "reps_total": len(rep),
        "top_rep": top_rep.SalesRep,
        "top_rep_revenue_m": round(top_rep.RevenueFY2025 / 1e6, 2),
        "top10_customer_share_pct": round(top10_share * 100, 1),
        "line_margin_pct": {k: round(v * 100, 1) for k, v in line_margin.items()},
        "line_yoy_pct": {k: round(v * 100, 1) for k, v in line_yoy.items()},
        "line_share_pct": {k: round(v * 100, 1) for k, v in line_share.items()},
        "conversion_3pt_value_m": round(quoted * 0.03 / 1e6, 2),
    }
    return summary


# --------------------------------------------------------------------------
# 8. Main
# --------------------------------------------------------------------------
def main():
    print("Generating Meridian Instruments simulated dataset ...")
    dim_date = build_dim_date()
    dim_rep = build_dim_salesrep()
    dim_customer = build_dim_customer()
    dim_product = build_dim_product()
    fact_sales = build_fact_sales(dim_date, dim_customer, dim_product, dim_rep)
    fact_quote = build_fact_quotation(fact_sales, dim_customer, dim_product, dim_rep)

    # Write CSVs
    tables = {
        "DimDate": dim_date,
        "DimCustomer": dim_customer.drop(columns=["SizeWeight"]),
        "DimProduct": dim_product,
        "DimSalesRep": dim_rep,
        # Facts keep only keys + measures — descriptive attributes live in the
        # dimensions (clean star schema; join through ProductKey for line /
        # category / brand, through CustomerKey for region / industry, etc.).
        "FactSales": fact_sales.drop(columns=["FY", "BusinessLine", "Category", "Brand"]),
        "FactQuotation": fact_quote.drop(columns=["FY", "BusinessLine"]),
    }
    for name, df in tables.items():
        df.to_csv(os.path.join(DATA_DIR, f"{name}.csv"), index=False)
        print(f"  wrote {name:14s} {len(df):>6,} rows")

    # Write a single Excel workbook (the Power BI source)
    xlsx = os.path.join(DATA_DIR, "MeridianInstruments_SalesData.xlsx")
    with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
        for name, df in tables.items():
            df.to_excel(xw, sheet_name=name, index=False)
    print(f"  wrote workbook  {os.path.basename(xlsx)}")

    # KPI summary
    summary = summarise(fact_sales, fact_quote, dim_customer, dim_rep)
    with open(os.path.join(DATA_DIR, "kpi_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print("\n=== FY2025 KPI summary ===")
    for k, v in summary.items():
        print(f"  {k:28s}: {v}")
    print("\nDone.")
    return summary


if __name__ == "__main__":
    main()
