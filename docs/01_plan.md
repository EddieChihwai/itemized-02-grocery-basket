# Stage 1 (`pace-plan`): Research Plan & Methodology — Itemized #02
**Project:** **Itemized #02** — *The \$50 Grocery Basket (Farm to Checkout)*  
**Author:** Eddie Chihwai — Data Analyst (`eddiechihwai.substack.com` | `chihwai.gumroad.com`)  
**Date:** 2026-12-26  
**Status:** Signed Off — Proceeding to Stage 2 (`profile-data` & `pace-analyze`)

---

## 1. Research Question & Editorial Standard
Almost everyone has had that quiet moment at the supermarket checkout lately: you put down a single basket of normal, everyday groceries—milk, bread, eggs, chicken, beef—and the screen flashes **\$50** (or more) for half a trolley.

When grocery bills feel heavier every year, two opposite stories float around:
- *"Farmers must be making a fortune off these high food prices."*
- *"Supermarkets must be pocketing half the bill."*

**Core Research Question:** When you spend **\$50 at the grocery store**, how many dollars actually reach the farmer who grew the food—and who splits the rest of your \$50 along the way (food factories, packaging, trucking, electricity, wholesale, advertising, and the supermarket itself)? And inside that supply chain, how much goes to **workers' pay vs. company profits vs. taxes vs. imported inputs**?

**Editorial & Analytical Bar:**
- **Tone:** Simple, clear, everyday English — zero opaque jargon, yet written and researched with the depth, care, and methodological rigor of a long-form Substack research paper. Every claim is backed by primary government data, explicit definitions, and transparent reconciliation checks.
- **Brand Identity:** **Itemized** by **Eddie Chihwai — Data Analyst** (`Chart: Eddie Chihwai • Itemized`).

---

## 2. Official Data Sources, Coverage & Grain (Immutable in `data/raw/`)
All datasets are authoritative U.S. government releases stored read-only in `data/raw/`:

| Official Source | Raw File(s) in `data/raw/` | Coverage | Exact Grain |
| :--- | :--- | :--- | :--- |
| **USDA ERS — Food Dollar Series (March 2026 release, Ag-FEDS benchmark)** *(via official Virginia Open Data Portal mirror)* | `usda_food_dollar_nominal_2007_2024.xlsx` & `usda_food_dollar_codebook.csv` | **2007–2024** (18 calendar years) | `1 row = 1 calendar year × 1 food channel/account × 1 supply-chain series/category × 1 primary factor` |
| **U.S. BLS Public API — CPI-U Food at Home (NSA)** | `bls_grocery_2015_2024.json` & `bls_grocery_2025_2026.json` (`CUUR0000SAF11`) | **Jan 2015 – Nov 2026** (143 months) | `1 row = 1 calendar month` |
| **U.S. BLS Public API — Avg Private Hourly Earnings (NSA)** | `bls_grocery_2015_2024.json` & `bls_grocery_2025_2026.json` (`CEU0500000003`) | **Jan 2015 – Nov 2026** (143 months) | `1 row = 1 calendar month` |
| **U.S. BLS Public API — 5 Core Grocery Staples** | `APU0000708111` (Eggs, Grade A Large, doz)<br>`APU0000702111` (White Pan Bread, lb)<br>`APU0000709112` (Fresh Whole Milk, gal)<br>`APU0000FF1101` (Boneless Chicken Breast, lb)<br>`APU0000703112` (100% Ground Beef, lb) | **Jan 2015 – Nov 2026** (143 months) | `1 row = 1 calendar month × 1 staple` |

*(Note: Whole Chicken `APU0000706111` and All Uncooked Ground Beef `APU0000FC1101` are also preserved in `data/raw/` as sensitivity cross-checks.)*

---

## 3. Confirmed Scope, KPIs & Conversion Rules

### A. Channel & Filtering Rules
- **Supermarket Groceries Only:** Filter the USDA Food Dollar dataset strictly to `Type = "Food"` and `Channel = "Food-at-home"` (excluding restaurant dining / food-away-from-home and alcohol).
- **Consistent Benchmark Horizon:** Use **2007–2024** from the March 2026 USDA ERS Ag-FEDS release so every year is calculated under the exact same input-output methodology (no splicing incompatible legacy models).

### B. Exact Core KPI Formulas
1. **\$50 Grocery Basket Share (\$):**
   `Basket_Share_USD = (Cents_per_Food_Dollar / 100) × 50`
   *Control Check:* In every year, the sum across all Industry Group categories (and across Marketing Bill Farm + Marketing shares) must reconcile to **100.0 cents (\$50.00)** within rounding tolerance (`±$0.05`).
2. **Primary Factor Split (Inside the \$50):**
   Using USDA's `ValueTypeDesc` (`Salary and benefits`, `Property income`, `Output taxes`, `Imported inputs`), quantify how much of the \$50 grocery bill goes to **human labor vs. capital/profits vs. taxes vs. imports**.
3. **Minutes of Work per Staple:**
   `Minutes_of_Work = (Item_Shelf_Price_USD / Avg_Private_Hourly_Earnings_USD) × 60`
   *Comparison Window (Signed Off):* **2015 Full-Year Average (Jan–Dec 2015)** vs. **2026 YTD Average (Jan–Nov 2026)** to eliminate single-month seasonal noise.
4. **Dual-Unit Conversions (Metric + U.S.):**
   - Weight: `1 lb = 0.453592 kg` → `Price_per_kg = Price_per_lb / 0.453592`
   - Volume: `1 US gal = 3.78541 L` → `Price_per_L = Price_per_gal / 3.78541`
   - Eggs: `per dozen` (universal across metric and U.S. markets).

---

## 4. Key Assumptions, Limitations & Methodological Notes
- **U.S. Domestic Food Supply Chain:** USDA ERS measures domestically produced U.S. food spending; while exact cents vary by country, the structural pattern (farm share vs. processing, packaging, logistics, and retail) illustrates how modern supermarket supply chains work globally.
- **Property Income ≠ Pure Profit:** In USDA national accounting, `Property income` includes business profits *plus* depreciation, interest, and rent—we will explain this clearly in plain English so readers never confuse it with net supermarket profit margin.
- **Nominal vs. Wage-Adjusted Prices:** Rather than only showing raw CPI inflation, expressing staples in **Minutes of Work** anchors prices to real private-sector earnings (`CEU0500000003`).
- **2026 YTD Window:** BLS data runs through **November 2026 (`2026-M11`)** (11 months of 2026); all 2026 averages will be explicitly labeled `2026 YTD (Jan–Nov)`.

---

## 5. Planned Visuals & Research Deliverables
1. **Chart 1 — The \$50 Grocery Basket Receipt (2024 Food-at-Home):** Full Farm-to-Checkout breakdown across USDA industry groups + primary factor insight (wages vs. property income vs. imports/taxes).
2. **Chart 2 — Did the Farmer's Share Shrink or Grow? (2007–2024):** 18-year trajectory of the farmer's share of a grocery dollar (Food-at-Home vs. Food-Away-from-Home contrast, highlighting 2008, 2010s, COVID-19, and the 2021–2024 inflation wave).
3. **Chart 3 — Everyday Staples in "Minutes of Work" (2015 Avg vs. 2026 YTD Avg, Dual `kg`/`L` & `lb`/`gal`):** Comparing Boneless Chicken Breast, 100% Ground Beef, Eggs, White Bread, and Whole Milk—showing which items actually got cheaper in work-minutes and which got harder to afford.
4. **Deep Research Deliverables (Stage 4):** 1-page+ detailed Data Analyst Fact Sheet (for 100% human long-form Substack writing), LinkedIn 3-slide PDF carousel, Power BI Star-Schema tables, and Gumroad pack.
