# Sales Reporting Dashboard — Power BI (simulated data)

A personal, end-to-end **sales analytics** project: simulate a realistic
business, model it as a star schema, build an interactive **Power BI** report,
and present the findings as a board-style **slide deck**.

The company — **Meridian Instruments Pte Ltd**, a precision-instruments
distributor & calibration house in South-East Asia — is **fictional**, and every
figure is **simulated** by the script in this repo. It exists purely to showcase
data-modelling, DAX, and reporting/storytelling skills.

![Executive overview](docs/page1_executive.png)

---

## FY2025 at a glance

| Metric | Value |
|---|---|
| Total revenue | **SGD 12.28M** |
| Year-on-year growth | **+15.8%** |
| Blended gross margin | **37.0%** |
| Orders fulfilled | **3,200** |
| Quote conversion (by value) | **29.3%** |
| Singapore share of revenue | **64%** |
| Rest-of-SEA growth | **+44%** |
| Reps at/above target | **4 of 7** |

*(All numbers are produced by `scripts/generate_data.py` and stored in
[`data/kpi_summary.json`](data/kpi_summary.json); the deck and this README read
from there, so everything stays in sync.)*

---

## The report — five pages

| | |
|---|---|
| **1 · Executive Overview** — KPIs, monthly trend FY24 vs FY25, revenue by line | ![](docs/page1_executive.png) |
| **2 · Lines & Products** — margin by business line, category mix, brand split | ![](docs/page2_lines_products.png) |
| **3 · Markets** — industry & region breakdown, new vs existing customers | ![](docs/page3_markets.png) |
| **4 · Sales Team** — revenue vs target by rep, top-10 customer concentration | ![](docs/page4_sales_team.png) |
| **5 · Pipeline** — quotation funnel and conversion by business line | ![](docs/page5_pipeline.png) |

> These previews are rendered from the simulated data by
> `scripts/build_dashboard_images.py`. The interactive `.pbix` is rebuilt in
> Power BI Desktop by following [`powerbi/BUILD_GUIDE.md`](powerbi/BUILD_GUIDE.md).

---

## What the analysis says

- Growth was **volume-led, not discount-led** — margin held flat at ~37% while
  revenue rose ~16%.
- The **service lines carry the margin**: Distribution is ~55% of revenue at only
  ~27% margin, while Manufacturing (~52%) and Calibration (~50%) are smaller but
  far more profitable and growing fastest (+27% / +21%).
- **Conversion is the biggest lever** — at ~29% of quoted value, a 3-point lift is
  worth ~SGD 1.3M.
- **Low concentration risk** — the top-10 customers are only ~14% of revenue, and
  new customers added ~9% of revenue this year.

The full narrative is in the slide deck:
[`slides/…Sales_Review.pdf`](slides/Meridian_Instruments_FY2025_Sales_Review.pdf)
(editable PowerPoint alongside it).

---

## Data model

A clean **star schema** — two fact tables, four conformed dimensions, joined
one-to-many on surrogate keys. Details and ER diagram in
[`powerbi/data-model.md`](powerbi/data-model.md).

```
        DimDate ─┐                  ┌─ DimProduct
                 ├─ FactSales ──────┤
     DimCustomer ┤                  └─ DimSalesRep
                 └─ FactQuotation
```

Descriptive attributes (business line, category, brand, industry, region,
customer type) live in the **dimensions only**; the facts hold keys and measures.

---

## Skills demonstrated

- **Data simulation** — a seeded NumPy/pandas model that hits realistic SME
  targets with seasonality, YoY growth, regional mix and order-level noise.
- **Dimensional modelling** — star schema, conformed dimensions, a marked date
  table for time intelligence.
- **DAX** — revenue/margin, `DATEADD` year-over-year, value-weighted quote
  conversion, target attainment ([`powerbi/measures.dax`](powerbi/measures.dax)).
- **Report design** — five linked pages with slicers and a consistent theme.
- **Executive storytelling** — a 10-slide review that turns the dashboard into a
  decision narrative.

---

## Reproduce it

```bash
pip install -r requirements.txt

python scripts/generate_data.py          # -> data/*.csv, .xlsx, kpi_summary.json
python scripts/build_dashboard_images.py # -> docs/page*.png
python scripts/build_pdf_deck.py         # -> slides/...pdf
```

Then build the interactive report by following
[`powerbi/BUILD_GUIDE.md`](powerbi/BUILD_GUIDE.md).

The data generator is deterministic (fixed seed), so you get the same numbers
every time. Change the company name, targets or product mix at the top of
`scripts/generate_data.py` and re-run to make the project your own.

---

## Repo structure

```
.
├── data/        simulated CSVs + Excel source + KPI summary
├── scripts/     data generator, chart/preview renderer, deck builders
├── powerbi/     DAX measures, theme, data-model doc, build guide
├── slides/      sales-review deck (PowerPoint + PDF)
├── docs/        rendered dashboard previews
└── README.md
```

---

*Meridian Instruments is a fictional company; all data is simulated for this
portfolio project. Built with Python (pandas, NumPy, Matplotlib, python-pptx) and
Microsoft Power BI.*
