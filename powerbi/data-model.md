# Data model

A classic **star schema**: two fact tables (sales and quotations) surrounded by
four conformed dimensions, joined one-to-many on their surrogate keys.

```mermaid
erDiagram
    DimDate     ||--o{ FactSales : DateKey
    DimCustomer ||--o{ FactSales : CustomerKey
    DimProduct  ||--o{ FactSales : ProductKey
    DimSalesRep ||--o{ FactSales : SalesRepKey
    DimDate     ||--o{ FactQuotation : DateKey
    DimCustomer ||--o{ FactQuotation : CustomerKey
    DimProduct  ||--o{ FactQuotation : ProductKey
    DimSalesRep ||--o{ FactQuotation : SalesRepKey

    DimDate {
        int DateKey PK
        date Date
        string FY
        string Quarter
        string MonthName
        int MonthNum
    }
    DimCustomer {
        int CustomerKey PK
        string CustomerName
        string Industry
        string Region
        string Country
        string CustomerType
    }
    DimProduct {
        int ProductKey PK
        string ProductName
        string Category
        string Brand
        string BusinessLine
    }
    DimSalesRep {
        int SalesRepKey PK
        string SalesRep
        string BaseRegion
        int AnnualTargetFY2025
    }
    FactSales {
        string OrderID
        int DateKey FK
        int CustomerKey FK
        int ProductKey FK
        int SalesRepKey FK
        int Quantity
        decimal Revenue
        decimal Cost
        decimal GrossProfit
    }
    FactQuotation {
        string QuoteID
        int DateKey FK
        int CustomerKey FK
        int ProductKey FK
        int SalesRepKey FK
        string Status
        decimal QuotedValue
    }
```

## Tables

| Table          | Type      | Grain                         | Rows  |
|----------------|-----------|-------------------------------|-------|
| `DimDate`      | Dimension | One row per calendar day      | 731   |
| `DimCustomer`  | Dimension | One row per customer          | 360   |
| `DimProduct`   | Dimension | One row per product / service | 141   |
| `DimSalesRep`  | Dimension | One row per sales rep         | 7     |
| `FactSales`    | Fact      | One row per sales order line  | 5,960 |
| `FactQuotation`| Fact      | One row per quotation line    | 6,884 |

Row counts are for the supplied seed; re-running `generate_data.py` with the same
seed reproduces them exactly.

## Relationships

All relationships are **single-direction, one-to-many** (dimension → fact):

| From (1)                | To (many)              | Key          |
|-------------------------|------------------------|--------------|
| `DimDate[DateKey]`      | `FactSales[DateKey]`   | DateKey      |
| `DimCustomer[CustomerKey]` | `FactSales[CustomerKey]` | CustomerKey |
| `DimProduct[ProductKey]`   | `FactSales[ProductKey]`  | ProductKey  |
| `DimSalesRep[SalesRepKey]` | `FactSales[SalesRepKey]` | SalesRepKey |
| `DimDate[DateKey]`      | `FactQuotation[DateKey]`   | DateKey   |
| `DimCustomer[CustomerKey]` | `FactQuotation[CustomerKey]` | CustomerKey |
| `DimProduct[ProductKey]`   | `FactQuotation[ProductKey]`  | ProductKey |
| `DimSalesRep[SalesRepKey]` | `FactQuotation[SalesRepKey]` | SalesRepKey |

Mark **`DimDate` as a date table** (Table tools → Mark as date table → `DimDate[Date]`)
so the time-intelligence measures work.

## Design notes

- **Descriptive attributes live in the dimensions only.** `BusinessLine`,
  `Category` and `Brand` are columns on `DimProduct`; `Industry`, `Region` and
  `CustomerType` are on `DimCustomer`. The fact tables hold just foreign keys and
  numeric measures — so every slice in the report flows through a relationship.
- **`GrossProfit`** is pre-computed on `FactSales` for convenience, but
  `Gross Margin %` is calculated as a measure (`DIVIDE([Gross Profit],[Total Revenue])`)
  so it aggregates correctly at every level.
- **Fiscal year = calendar year** in this dataset (FY2025 = Jan–Dec 2025), which
  keeps the time-intelligence simple. Swap in a `DATEADD`/`SAMEPERIODLASTYEAR`
  variant if you move to a non-calendar fiscal year.
