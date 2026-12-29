# Stage 3 (`pace-construct` & `powerbi-handoff`): Build Summary & Verification — Itemized #02
**Project:** **Itemized #02** — *The \$50 Grocery Basket (Farm to Checkout)*  
**Author:** Eddie Chihwai — Data Analyst (`eddiechihwai.substack.com` | `chihwai.gumroad.com`)  
**Date:** 2026-12-27  
**Status:** Signed Off — Approved (2026-12-28)

---

## 1. What Was Built

| Deliverable | File | Purpose |
| :--- | :--- | :--- |
| **Repeatable ETL & Star-Schema Pipeline** | [build_datasets.py](../src/build_datasets.py) | Applies all 5 approved Stage 2 rules to immutable raw files and emits 6 analytical CSVs + 7 Power BI Star-Schema CSVs |
| **Custom \$50 Basket Receipt Calculator** | [basket_calculator.py](../src/basket_calculator.py) | CLI + Python module breaking down any checkout amount, year (`2007–2024`), account, or custom aisle trolley |
| **PostgreSQL Read-Only Views** | [01_postgres_views.sql](../sql/01_postgres_views.sql) | `NUMERIC(12,2)` Star-Schema & mart views (`vw_50_basket_receipt_2024`, `vw_staples_work_minutes_2015_vs_2026`) |
| **BigQuery Standard SQL Views** | [02_bigquery_views.sql](../sql/02_bigquery_views.sql) | Partition-filtered, backtick-quoted views using `SAFE_DIVIDE` *(Power BI Import Mode advised)* |
| **Power BI Star-Schema & DAX Spec** | [powerbi_model_spec.md](../outputs/powerbi_model_spec.md) | 5 dimensions + 2 facts, `1 -> *` single-direction relationships, DAX measures & exact card benchmarks |
| **Verification Notebook** | [02_construct_and_verify.ipynb](../notebooks/02_construct_and_verify.ipynb) | Executed walkthrough verifying receipts, contrasting trolleys, processing tiers & FK integrity |
| **Automated Accuracy Test Suite** | [test_stage3_reconciliation.py](../tests/test_stage3_reconciliation.py) | 6 `pytest` checks covering SHA-256 immutability, row counts, math reconciliation & Star-Schema keys |

> `[Bridge Concept]` **`uv` Runner:** We run our Python scripts with `uv run --with pandas ... python src/build_datasets.py`. Think of `uv` as a fast helper that grabs the exact Python libraries needed for a script without cluttering your whole computer.

---

## 2. Processed Datasets (`data/processed/`)

| File | Rows | Declared Grain |
| :--- | ---: | :--- |
| `usda_food_dollar_clean.csv` | 102,600 | `1 row = year × account × concept × category × value_type × unit` (`Type = "Food"`, `2007–2024`) |
| `usda_2024_receipt_50_basket.csv` | 13 | `1 row = 1 supply-chain industry stage` (`2024 Food-at-home`, pivoted across 4 primary factors) |
| `usda_farm_share_trends_2007_2024.csv` | 54 | `1 row = year × channel` (`All`, `Food-at-home`, `Food-away-from-home`) |
| `usda_2024_aisle_farm_share.csv` | 27 | `1 row = 1 retail supermarket aisle` (excludes `Xf1126`: food consumed on farms) |
| `bls_monthly_grocery_wages_2015_2026.csv` | 1,001 | `1 row = month × core BLS series` (`143 months × 7 series`, dual U.S./Metric + work-minutes) |
| `bls_staples_2015_vs_2026_comparison.csv` | 5 | `1 row = 1 core staple` (`2015 Full-Year Avg` vs. `2026 YTD Jan–Nov Avg` + 2015–2026 peak month) |
| `sample_50_basket_receipt_output.csv` | 13 | Exported sample \$50.00 receipt from `basket_calculator.py --export-csv` |

---

## 3. Two Key Verification Catches Fixed During Construction
1. **USDA Labels for Category IDs `17` & `18`:** In the raw workbook, `category_id` `17` and `18` switch between `"Farm share"`/`"Marketing share"` (in cents rows) and `"Farm value"`/`"Marketing value"` (in million-dollar rows). We standardized `dim_industry_category` to `"Farm share"` and `"Marketing share"` so the dimension has exactly **19 unique rows** with **0 duplicate primary keys**.
2. **Preserving Explicit Blank Rows in Power BI Fact Tables:** Using `pivot_table()` dropped the 75 blank `(year, account, concept, category, value_type)` pairs belonging to the restaurant per-diem row (`Food-away-from-home`). Switching to `.unstack("unit")` preserved all **51,300** USDA fact keys explicitly with zero silent row drops.

---

## 4. Mandatory Reconciliation Results (`6/6 PASSED`)
Running `src/build_datasets.py`, `src/basket_calculator.py --export-csv`, and `pytest tests/test_stage3_reconciliation.py -v` produced **6 passed, 0 failed**:

- **Raw Data Immutability:** SHA-256 checksums for the raw USDA workbook and codebook are 100% unchanged.
- **2024 \$50 Food-at-Home Marketing Bill:** **\$9.25 Farm Share (18.5¢)** + **\$40.75 Post-Farm Chain (81.5¢)** = **\$50.00 (100.0¢)**.
- **2024 \$50 Industry Group Bill (13 stages):** Sums to **100.1¢ (\$50.05)** — USDA 1-decimal rounding (`±0.2¢` tolerance verified across all **18 years**, `2007–2024`).
- **2024 \$50 Primary Factor Bill (top-level 4 factors):** Sums to **100.1¢ (\$50.05)**, led by **Workers' Pay & Benefits at 47.2¢ (\$23.60)**. *(Note: summing all 52 rounded cells of the 13 × 4 industry-by-factor matrix equals 99.8¢ due to independent 1-decimal rounding.)*
- **BLS Staples & Wages (2015 Avg vs. 2026 YTD Jan–Nov):**
  - Hourly Wage: **\$25.01/hr → \$37.62/hr (+50.4%)**; latest Nov 2026 wage = **\$38.22/hr** (`\$50.00 ≈ 78.5 mins` of average work).
  - 5-Staple Mini-Basket: **\$14.91 (35.75 work mins) → \$19.26 (30.71 work mins)**.
  - Oct 2025 (`2025-M10`) blank cells retained as `NaN`; 2015 (12/12 months) and 2026 YTD (11/11 months) 100% complete across all 7 core series.
- **Power BI Star-Schema `1 -> *` Integrity:** All 5 dimensions have **0 nulls, 0 duplicates**; both Fact tables (`51,300` + `1,001` rows) have **0 duplicate grain keys, 0 orphan foreign keys**.

---

## 5. Bonus Deep-Research Finding From the Custom Calculator
When we run `basket_calculator.py` on **two contrasting \$50 trolleys**:
- **Whole-Staples Trolley (\$50)** *(Eggs \$10, Beef \$15, Fresh Milk \$10, Fresh Fruits \$7.50, Fresh Vegetables \$7.50)* → **Farmer gets \$24.79 (49.6¢/\$1)**
- **Packaged/Processed Trolley (\$50)** *(Bakery \$10, Snacks \$10, Soft Drinks \$10, Cereals \$10, Frozen Prepared Foods \$10)* → **Farmer gets \$4.07 (8.1¢/\$1)**

That is a **6.1× difference** in how much of the exact same \$50 checkout bill reaches farmers—pure gold for your long-form Substack paper and a compelling Gumroad calculator demo.

**How to Explain This Stage to Readers / Stakeholders:**
> *"Before designing a single chart, we turned our approved data rules into repeatable code, built an interactive \$50 Grocery Basket calculator, modeled the data into clean SQL and Power BI tables, and ran six automated accuracy checks. Every raw file is untouched, every dollar reconciles back to the USDA tables, and every lookup link in Power BI matches cleanly with zero missing keys."*
