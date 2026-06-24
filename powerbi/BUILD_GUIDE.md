# Build guide — recreating the dashboard in Power BI Desktop

This walks through rebuilding the five-page report from the simulated source.
Everything here is reproducible from the files in `data/`. Allow ~30–45 minutes.

> The committed `slides/…pdf` and `docs/page*.png` show the finished result, so
> you always have a visual target to match.

## 0. Prerequisites
- **Power BI Desktop** (free, Windows). Mac users can follow along in the
  service or use a Windows VM.
- The generated data in `data/` — either run `python scripts/generate_data.py`
  yourself or use the committed CSVs / `MeridianInstruments_SalesData.xlsx`.

## 1. Load the data
1. **Home → Get data → Excel workbook** and pick
   `data/MeridianInstruments_SalesData.xlsx`
   (or **Get data → Text/CSV** and add each file in `data/`).
2. In the Navigator, tick all six tables:
   `DimDate, DimCustomer, DimProduct, DimSalesRep, FactSales, FactQuotation`.
3. Click **Transform Data** to open Power Query and confirm:
   - key columns (`*Key`) are **Whole number**,
   - `Revenue / Cost / GrossProfit / QuotedValue` are **Decimal number**,
   - `Date` is **Date**.
   Then **Close & Apply**.

## 2. Apply the theme (optional but recommended)
**View → Themes → Browse for themes** → select `powerbi/MeridianTheme.json`.
This sets the navy/mauve palette used throughout.

## 3. Model the relationships
Open **Model view** and create these one-to-many links (drag dimension key onto
the matching fact key). Power BI may auto-detect some; verify all eight exist and
that cross-filter direction is **Single**:

```
DimDate[DateKey]        → FactSales[DateKey]        and → FactQuotation[DateKey]
DimCustomer[CustomerKey]→ FactSales[CustomerKey]    and → FactQuotation[CustomerKey]
DimProduct[ProductKey]  → FactSales[ProductKey]     and → FactQuotation[ProductKey]
DimSalesRep[SalesRepKey]→ FactSales[SalesRepKey]    and → FactQuotation[SalesRepKey]
```

Select `DimDate`, then **Table tools → Mark as date table → `Date`**.

## 4. Add the measures
Create a measures home: **Home → Enter data**, name it `_Measures`, load the empty
table. Then paste each measure from [`measures.dax`](measures.dax)
(**Home → New measure**, one at a time). Format `%` measures as Percentage and
revenue measures as Currency / Whole number as appropriate.

## 5. Build the report pages
Canvas size for every page: **View → Page view → 1280 × 720** (or 16:9). Add a
text box title at the top of each page. Add the slicers listed per page from the
relevant dimension columns.

### Page 1 — Executive Overview
- **4 KPI cards:** `Total Revenue`, `Gross Margin %`, `Order Count`, `YoY Growth %`
- **Line chart** — *Monthly Revenue, FY2024 vs FY2025*: Axis `DimDate[MonthName]`
  (sort by `MonthNum`), Legend `DimDate[FY]`, Values `Total Revenue`.
- **Clustered bar** — *Revenue by Business Line*: Axis `DimProduct[BusinessLine]`,
  Values `Total Revenue`.
- Slicers: `DimDate[FY]`, `DimProduct[BusinessLine]`, `DimCustomer[Region]`.

### Page 2 — Lines and Products
- **Line + clustered column combo** — *Revenue and Gross Margin by Business Line*:
  Axis `DimProduct[BusinessLine]`, Column `Total Revenue`, Line `Gross Margin %`.
- **Bar** — *Revenue by Product Category*: Axis `DimProduct[Category]`,
  Values `Total Revenue`.
- **Donut** — *Revenue by Brand*: Legend `DimProduct[Brand]`, Values `Total Revenue`.
- Slicers: `DimDate[FY]`, `DimProduct[BusinessLine]`, `DimProduct[Category]`.

### Page 3 — Markets
- **Bar** — *Revenue by Industry*: Axis `DimCustomer[Industry]`, Values `Total Revenue`.
- **Bar** — *Revenue by Region*: Axis `DimCustomer[Region]`, Values `Total Revenue`.
- **Donut** — *Revenue, New vs Existing Customers*: Legend `DimCustomer[CustomerType]`,
  Values `Total Revenue`.
- Slicers: `DimDate[FY]`, `DimCustomer[Region]`, `DimCustomer[Industry]`.

### Page 4 — Sales Team
- **Clustered column** — *Revenue vs Target by Sales Rep*: Axis `DimSalesRep[SalesRep]`,
  Values `Annual Target FY2025` and `Total Revenue`.
- **Bar** — *Top 10 Customers by Revenue*: Axis `DimCustomer[CustomerName]`,
  Values `Total Revenue`; filter **Top N = 10** by `Total Revenue`.
- Slicers: `DimDate[FY]`, `DimSalesRep[SalesRep]`, `DimCustomer[Region]`.

### Page 5 — Pipeline
- **Bar** — *Quotation Pipeline by Status*: Axis `FactQuotation[Status]`,
  Values `Total Quoted`.
- **Clustered column** — *Conversion Rate by Business Line*:
  Axis `DimProduct[BusinessLine]`, Values `Conversion %`.
- Slicer: `DimProduct[BusinessLine]`.

## 6. Finishing touches
- Turn on **Edit interactions** as desired so slicers cross-filter the visuals.
- **File → Save** as `MeridianInstruments.pbix` inside `powerbi/`.
- Optionally **File → Export → Export to PDF** and screenshot each page into
  `docs/` to refresh the previews / slide deck.

## Sanity check — your numbers should match `data/kpi_summary.json`
Total Revenue ≈ **$12.28M**, YoY ≈ **+15.8%**, Gross Margin ≈ **37.0%**,
Orders ≈ **3,200**, Conversion ≈ **29.3%**, Singapore ≈ **64%** of revenue.
