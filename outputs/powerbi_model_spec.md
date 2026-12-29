# Power BI Star-Schema & DAX Handoff Specification — Itemized #02
**Project:** **Itemized #02** — *The \$50 Grocery Basket (Farm to Checkout)*  
**Author:** Eddie Chihwai — Data Analyst (`eddiechihwai.substack.com` | `chihwai.gumroad.com`)  
**Date:** 2026-12-27  
**Data Location:** `data/processed/powerbi/` (7 UTF-8 CSV files, ISO-8601 `YYYY-MM-DD` dates)  
**SQL Mirror:** [01_postgres_views.sql](../sql/01_postgres_views.sql) & [02_bigquery_views.sql](../sql/02_bigquery_views.sql)  
**Storage Mode Advice:** Use **Import Mode** (NOT DirectQuery). The entire Star Schema is ~52,600 rows (<5 MB), so Import Mode loads into Power BI memory in seconds and delivers instant slicer responsiveness with zero repeated cloud query costs.

---

## 1. Table & Grain Catalog (Verified Zero Nulls / Zero Duplicate PKs)

| Table Name (`.csv`) | Role | Rows | Primary / Composite Key | Declared Grain ("What 1 Row Represents") |
| :--- | :--- | ---: | :--- | :--- |
| `dim_date` | Dimension | 240 | `date_key` | 1 calendar month (`2007-01-01` to `2026-12-01`) |
| `dim_usda_account` | Dimension | 38 | `account_code` | 1 USDA Food account (`All`, channel totals, & detail aisles) |
| `dim_industry_category` | Dimension | 19 | `category_id` | 1 USDA supply-chain category (`1–14` industry, `15–19` totals/bill) |
| `dim_primary_factor` | Dimension | 5 | `value_type_id` | 1 value-added factor (`Total` + 4 factor components) |
| `dim_bls_series` | Dimension | 7 | `series_id` | 1 core U.S. BLS series (`2` macro + `5` grocery staples) |
| `fact_usda_food_dollar` | Fact | 51,300 | `(date_key, account_code, concept, category_id, value_type_id)` | 1 annual USDA Food Dollar metric (cents, \$50 share, & \$M pivoted side-by-side) |
| `fact_bls_grocery_monthly` | Fact | 1,001 | `(date_key, series_id)` | 1 monthly BLS observation with dual U.S./Metric prices & work-minutes |

> **Why separate `cents_per_food_dollar` and `million_usd` into columns?** In the raw USDA workbook, cents and millions of dollars are stacked in the same `Value` column. Pivoting them into separate Fact columns prevents accidentally summing cents and millions together in Power BI charts.

> **Note on Canonical Names (`category_id` 17 & 18):** In the raw USDA workbook, IDs `17` and `18` switch labels between `"Farm share"` / `"Marketing share"` (for cents) and `"Farm value"` / `"Marketing value"` (for millions). In `dim_industry_category`, they are unified cleanly to `"Farm share"` and `"Marketing share"` so each `category_id` stays strictly unique.

---

## 2. Model View Relationships (1-to-Many, Single-Direction)

Configure every relationship below in Power BI **Model View** with **Cross-filter direction = Single** and **Active = Yes**:

| From (1-Side Dimension) | To (*-Side Fact) | Cardinality | Direction | Active |
| :--- | :--- | :---: | :---: | :---: |
| `dim_date[date_key]` | `fact_usda_food_dollar[date_key]` | `1 -> *` | Single | Yes |
| `dim_usda_account[account_code]` | `fact_usda_food_dollar[account_code]` | `1 -> *` | Single | Yes |
| `dim_industry_category[category_id]` | `fact_usda_food_dollar[category_id]` | `1 -> *` | Single | Yes |
| `dim_primary_factor[value_type_id]` | `fact_usda_food_dollar[value_type_id]` | `1 -> *` | Single | Yes |
| `dim_date[date_key]` | `fact_bls_grocery_monthly[date_key]` | `1 -> *` | Single | Yes |
| `dim_bls_series[series_id]` | `fact_bls_grocery_monthly[series_id]` | `1 -> *` | Single | Yes |

*(Mark `dim_date` as a Date Table on `date_key` in Table Tools -> Mark as date table. Note: USDA rows anchor on `YYYY-01-01`, so annual visuals filter cleanly by `dim_date[year]` without repeating across 12 months.)*

**Why Single-Direction Filtering?** Single-direction filters keep slicer behavior predictable: selecting a year in `dim_date` filters *both* Fact tables cleanly without accidentally causing circular paths or unexpected blank rows across dimensions.

---

## 3. Copy-Paste DAX Measures & Reconciliation Benchmarks

> `[Bridge Concept]` **`CALCULATE(expression, filter1, ...)`**: In Power BI DAX, `CALCULATE` lets you temporarily override or add filters to a calculation—like saying *"compute the sum of cents, but only for `Farm share` inside `Food-at-home`."* Always pair it with `DIVIDE(a, b, 0)` instead of `/` so division by zero safely returns `0`.

```dax
-- === USDA FOOD DOLLAR & $50 BASKET MEASURES ===

Cents per Food Dollar =
SUM ( fact_usda_food_dollar[cents_per_food_dollar] )

USD per $50 Basket =
DIVIDE ( [Cents per Food Dollar], 100, 0 ) * 50

Farm Share (Cents) =
CALCULATE (
    [Cents per Food Dollar],
    fact_usda_food_dollar[concept] = "Marketing bill",
    dim_industry_category[category_name] = "Farm share"
)

Farm Share ($ of $50) =
DIVIDE ( [Farm Share (Cents)], 100, 0 ) * 50

Marketing Share (Cents) =
CALCULATE (
    [Cents per Food Dollar],
    fact_usda_food_dollar[concept] = "Marketing bill",
    dim_industry_category[category_name] = "Marketing share"
)

Marketing Share ($ of $50) =
DIVIDE ( [Marketing Share (Cents)], 100, 0 ) * 50

Industry Stage ($ of $50) =
CALCULATE (
    [USD per $50 Basket],
    fact_usda_food_dollar[concept] = "Industry group bill",
    dim_industry_category[is_industry_detail] = TRUE ()
)

Workers Pay & Benefits ($ of $50) =
CALCULATE (
    [USD per $50 Basket],
    fact_usda_food_dollar[concept] = "Primary factor bill",
    dim_primary_factor[value_type_id] = 2
)

-- === BLS GROCERY PRICES & MINUTES OF WORK MEASURES ===

Avg Shelf Price (US) =
AVERAGE ( fact_bls_grocery_monthly[price_us] )

Avg Shelf Price (Metric) =
AVERAGE ( fact_bls_grocery_monthly[price_metric] )

Avg Hourly Wage ($) =
CALCULATE (
    AVERAGE ( fact_bls_grocery_monthly[raw_value] ),
    dim_bls_series[series_id] = "CEU0500000003"
)

Work Minutes per Staple =
DIVIDE ( [Avg Shelf Price (US)], [Avg Hourly Wage ($)], 0 ) * 60

Work Minutes (2015 Full Year) =
CALCULATE (
    [Work Minutes per Staple],
    dim_date[comparison_period] = "2015 Full Year"
)

Work Minutes (2026 YTD) =
CALCULATE (
    [Work Minutes per Staple],
    dim_date[comparison_period] = "2026 YTD (Jan-Nov)"
)

Work Minutes Change % =
DIVIDE (
    [Work Minutes (2026 YTD)] - [Work Minutes (2015 Full Year)],
    [Work Minutes (2015 Full Year)],
    0
)
```

### Mandatory Power BI Reconciliation Benchmarks
Put each measure on a Power BI Card filtered as shown below — **every card must match Python & SQL to the penny**:

| Measure | Required Card Filter | Exact Control Total |
| :--- | :--- | :--- |
| `Farm Share (Cents)` | `year = 2024`, `account_code = "Xf1100"` | **18.5¢** |
| `Farm Share ($ of $50)` | `year = 2024`, `account_code = "Xf1100"` | **\$9.25** |
| `Marketing Share (Cents)` | `year = 2024`, `account_code = "Xf1100"` | **81.5¢** |
| `Marketing Share ($ of $50)` | `year = 2024`, `account_code = "Xf1100"` | **\$40.75** |
| `Industry Stage ($ of $50)` | `year = 2024`, `account_code = "Xf1100"`, `Food retail` | **\$14.50** |
| `Industry Stage ($ of $50)` | `year = 2024`, `account_code = "Xf1100"`, `Food processing` | **\$13.85** |
| `Industry Stage ($ of $50)` | `year = 2024`, `account_code = "Xf1100"` (Total all 13) | **\$50.05** *(USDA 1-dec rounding)* |
| `Workers Pay & Benefits ($ of $50)` | `year = 2024`, `account_code = "Xf1100"` | **\$23.60** (`47.2¢`) |
| `Avg Hourly Wage ($)` | `comparison_period = "2015 Full Year"` | **\$25.01/hr** |
| `Avg Hourly Wage ($)` | `comparison_period = "2026 YTD (Jan-Nov)"` | **\$37.62/hr** |
| 5-Staple Mini-Basket Price (Sum) | `comparison_period = "2015 Full Year"` | **\$14.91** (`35.8 mins`) |
| 5-Staple Mini-Basket Price (Sum) | `comparison_period = "2026 YTD (Jan-Nov)"` | **\$19.26** (`30.7 mins`) |

---

## 4. Recommended 3-Page Report Layout

1. **Page 1 — The \$50 Grocery Basket Receipt (2024):**
   - Top KPI Cards: **Farm Share (\$9.25)** | **Post-Farm Chain (\$40.75)** | **Workers' Pay & Benefits (\$23.60)** | **Supermarket Retail (\$14.50)**
   - Horizontal Bar Chart: `Industry Stage ($ of $50)` by `dim_industry_category[plain_english_name]`
   - Stacked Bar: Primary Factor split inside each stage (`Workers' Pay` vs. `Profit/Rent/Interest/Depr.` vs. `Taxes` vs. `Imports`)
   - Slicers: `dim_date[year]`, `dim_usda_account[account_name]` (default `Food at home`)
2. **Page 2 — Farm Share Over Time & By Aisle (2007–2024):**
   - Line Chart: `Farm Share (Cents)` over `dim_date[year]` comparing `Food-at-home` vs. `Food-away-from-home` vs. `All`
   - Ranked Bar Chart: 27 Supermarket Retail Aisles (`is_retail_aisle = TRUE`) colored by `processing_tier`
3. **Page 3 — Everyday Staples in Minutes of Work (2015 vs. 2026 YTD):**
   - Clustered Bar Chart: `Work Minutes (2015 Full Year)` vs. `Work Minutes (2026 YTD)` across the 5 core staples
   - Monthly Trend Line (2015–2026): Egg spike context (`$6.23/doz` peak in 2025) & steady Ground Beef climb
   - Summary Table with both U.S. (`$/lb`, `$/gal`) and Metric (`$/kg`, `$/L`) columns

---

## 5. How to Explain This Data Model (Plain English)
> *"Instead of dumping every number into one giant spreadsheet, we split the data into **two fact tables** (annual USDA supply-chain breakdowns and monthly BLS grocery prices) connected to **five lookup tables** (dates, supermarket aisles, supply-chain stages, cost factors, and staple definitions). Every lookup table has unique IDs with zero blanks, so filtering a year or supermarket aisle updates every chart accurately without double-counting a single cent."*
