# Stage 2 (`pace-analyze`): Data Audit, Deep EDA & Proposed Cleaning Rules — Itemized #02
**Project:** **Itemized #02** — *The \$50 Grocery Basket (Farm to Checkout)*  
**Author:** Eddie Chihwai — Data Analyst (`eddiechihwai.substack.com`)  
**Date:** 2026-12-26  
**Status:** Signed Off — Rules 1–5 Approved (2026-12-27)  
**Interactive Notebook:** [01_eda.ipynb](../notebooks/01_eda.ipynb)

---

## 1. Raw Data Audit Summary (`profile-data` + Notebook Verification)

| Raw File (`data/raw/`) | Rows × Cols | Duplicates | Missing / Non-Numeric Values | Key Structural Finding |
| :--- | :---: | :---: | :---: | :--- |
| `usda_food_dollar_nominal_2007_2024.xlsx` (`Data` sheet) | 126,900 × 13 *(with `header=1`)* | **0** exact; **0** composite PK dupes | **150 nulls (0.12%)** — all inside 1 restaurant per-diem detail row (`Food-away-from-home`) | Row 0 is a title banner; real headers start on Row 1 (`header=1`). **0 nulls** in all `Food-at-home` rows. |
| `usda_food_dollar_codebook.csv` | 782 × 2 | **0** | **0** | `ACCOUNT` is a clean unique primary key (`782` accounts). |
| `bls_grocery_2015_2024.json` + `bls_grocery_2025_2026.json` | 1,286 monthly rows across 9 series | **0** `(series_id, date)` dupes | **8** `'-'` values in **Oct 2025 (`2025-M10`)** across CPI/price series + 1 missing month (`2020-05`) in non-core Whole Chicken | All **7 core series** have **100% completeness** in both **2015 (12/12 months)** and **2026 YTD (11/11 months, Jan–Nov 2026)**. |

---

## 2. Headline Research Findings (Verified in `notebooks/01_eda.ipynb`)

### A. Inside the \$50 Grocery Basket (2024 USDA `Food-at-home`)
1. **Marketing Bill (Farm vs. Everyone Else):**
   - **Farm Share:** **18.5¢ per \$1** (**\$9.25** of a \$50 grocery bill).
   - **Marketing Share (Processing, Retail, Wholesale, Transport, etc.):** **81.5¢ per \$1** (**\$40.75** of \$50).
   - *Important Distinction:* Overall "All Food" (which mixes supermarkets and restaurants) shows a **11.8¢** farm share because restaurants have only a **7.1¢** farm share. Filtering strictly to **Food-at-Home** gives readers the honest supermarket number (**18.5¢**).
2. **Industry Group Bill (Pure Value Added at Each Stage, 2024):**
   - **Food Retail (Supermarkets):** **29.0¢** (**\$14.50**) — *of which \$7.95 (15.9¢) goes to store workers' wages & benefits, \$3.90 (7.8¢) to property income (rent, depreciation, interest, profit), \$2.30 (4.6¢) to output taxes, and \$0.30 (0.6¢) to imports.*
   - **Food Processing (Factories & Packaging):** **27.7¢** (**\$13.85**)
   - **Food Wholesale (Distributors):** **11.5¢** (**\$5.75**)
   - **Transportation & Storage:** **6.3¢** (**\$3.15**)
   - **Direct Farm Value-Added (Livestock 5.0¢ + Crops 3.9¢ + Forestry/Fishing/Ag Services 1.3¢):** **10.2¢** (**\$5.10**) *(Gross farm share is 18.5¢ because farmers buy seeds, feed, fertilizer, fuel, and finance from other sectors.)*
   - **Agribusiness (Inputs):** **4.8¢** (**\$2.40**)
   - **Finance & Insurance:** **4.0¢** (**\$2.00**)
   - **Energy:** **3.2¢** (**\$1.60**)
   - **Advertising:** **1.8¢** (**\$0.90**)
   - **Legal & Accounting:** **1.4¢** (**\$0.70**)
   - **Food Services (ancillary):** **0.2¢** (**\$0.10**)
   - *Reconciliation Check:* Sum = `100.1¢` (`$50.05`) due to USDA 1-decimal rounding (within `±$0.05` tolerance).
3. **Primary Factor Bill (Who Actually Gets Paid Across the Whole Chain, 2024):**
   - **Salary & Benefits (Human Workers):** **47.2¢** (**\$23.60 of \$50**) — nearly half of every grocery bill pays people's wages and benefits.
   - **Property Income (Profits + Rent + Interest + Depreciation):** **37.4¢** (**\$18.70**)
   - **Imported Inputs:** **7.8¢** (**\$3.90**)
   - **Output Taxes (net of farm subsidies):** **7.7¢** (**\$3.85**)

### B. 18-Year Trend (2007–2024, Food-at-Home Farm Share)
- **Mean:** 19.45¢ | **Median:** 19.15¢ | **IQR:** 18.32¢–19.98¢ | **Range:** 16.90¢ (2020) to 22.50¢ (2014).
- Even during the 2021–2024 grocery inflation wave, the farmer's share briefly touched **19.8¢** in 2022 before falling back to **18.5¢** in 2024—still **1.1¢ lower than 2007 (19.6¢)** and **4.0¢ below its 2014 peak (22.5¢)**.

### C. Aisle-by-Aisle Spread (2024 Food-at-Home Farm Share per \$50)
Not every aisle behaves the same way—the more processed the product, the smaller the farmer's cut:
- **Highest Farm Share:** Fresh Eggs (**69.1¢** / \$34.55), Beef (**52.2¢** / \$26.10), Tree Nuts (**51.0¢** / \$25.50), Fresh Milk (**50.8¢** / \$25.40), Fresh Fruits (**39.6¢** / \$19.80), Poultry (**30.4¢** / \$15.20).
- **Lowest Farm Share:** Cereals (**11.0¢** / \$5.50), Snack Foods (**9.7¢** / \$4.85), Bakery Products (**4.8¢** / \$2.40), Soft Drinks & Bottled Water (**1.3¢** / \$0.65).

### D. Everyday Staples in "Minutes of Work" (2015 Full-Year Avg vs. 2026 YTD Avg, Jan–Nov 2026)
- **Average Private Hourly Earnings:** **\$25.01/hr** (2015) → **\$37.62/hr** (2026 YTD) (**+50.4%**).
- **Food-at-Home CPI:** **242.2** (2015) → **320.9** (2026 YTD) (**+32.5%**).
- **5-Staple Mini-Basket:** Sticker price jumped **+29.2%** (**\$14.91 → \$19.26**), yet **Minutes of Work fell -14.1%** (**35.8 mins → 30.7 mins**):
  - **100% Ground Beef:** \$4.17/lb (\$9.19/kg) → \$6.80/lb (\$14.99/kg) (**+63.1%**) | **10.0 → 10.8 mins (+8.5% harder to afford)** — the sole staple that outpaced wages!
  - **White Pan Bread:** \$1.44/lb (\$3.18/kg) → \$1.84/lb (\$4.05/kg) (**+27.6%**) | **3.5 → 2.9 mins (-15.2%)**
  - **Fresh Whole Milk:** \$3.42/gal (\$0.90/L) → \$4.16/gal (\$1.10/L) (**+21.8%**) | **8.2 → 6.6 mins (-19.0%)**
  - **Boneless Chicken Breast:** \$3.41/lb (\$7.52/kg) → \$4.15/lb (\$9.15/kg) (**+21.7%**) | **8.2 → 6.6 mins (-19.1%)**
  - **Eggs (Grade A Large):** \$2.47/doz → \$2.31/doz (**-6.6%**) | **5.9 → 3.7 mins (-37.9%)** *(Research note: 2015 was an avian-flu spike year, and eggs spiked again to \$6.23/doz in 2025 before cooling in 2026—a crucial detail to explain in the article!)*

---

## 3. Proposed Cleaning & Exclusion Rules (For Stage 2 Sign-Off)

1. **Rule 1 — USDA Header Offset (`header=1`):** Load `usda_food_dollar_nominal_2007_2024.xlsx` (`Data` sheet) skipping row 0 (`header=1`) → **126,900 rows**, 0 duplicate composite keys.
2. **Rule 2 — Exclude Non-Supermarket Detail Account `Xf1126` from Retail Aisle Charts:** `Xf1126` (*Food consumed on farms*) has a 100.0¢ farm share by definition because it is never sold at a supermarket checkout. Keep it in the raw/master table for auditability, but exclude it from supermarket aisle rankings.
3. **Rule 3 — Retain Negative `Output taxes` Values:** Keep negative `Output taxes` (e.g., `-0.2¢` in `Crops`) unchanged—they represent net farm subsidies in USDA accounting, not errors.
4. **Rule 4 — Keep `2025-M10` BLS `'-'` as Explicit `NaN`:** Convert BLS `'-'` strings in October 2025 (`2025-M10`) to `NaN` without imputation. Zero impact on 2015 Full-Year or 2026 YTD (Jan–Nov) averages.
5. **Rule 5 — Core vs. Sensitivity BLS Series:** Build Stage 3 analytical tables and Power BI facts on the **7 core series** (all 100% complete in 2015 and 2026 YTD); retain Whole Chicken (`APU0000706111`) and All Uncooked Ground Beef (`APU0000FC1101`) only in raw/sensitivity reference.

**How to Explain These Rules to Readers:**
> *"Every number comes straight from official USDA and U.S. Bureau of Labor Statistics files. We separated supermarket groceries from restaurant meals so we wouldn't distort the farmer's cut, kept October 2025's missing federal price survey blank rather than guessing, and left out food eaten directly on farms when ranking supermarket aisles."*
