# Itemized #02: The $50 Grocery Basket (Farm to Checkout) — Data & Calculator Pack

**Created by Eddie Chihwai | Data Analyst (`eddiechihwai.substack.com` | `chihwai.gumroad.com`)**

Thank you for downloading the **Itemized #02 Data & Calculator Pack**! Every number is drawn from official U.S. government datasets, cleaned reproducibly in Python, and verified with automated reconciliation tests.

## What Is Inside This Pack
1. `datasets/` — 7 cleaned CSV datasets:
   - `usda_food_dollar_clean.csv` (`102,600` rows, 2007–2024 USDA Food accounts)
   - `usda_2024_receipt_50_basket.csv` (13 supply-chain stages × 4 primary factors)
   - `usda_farm_share_trends_2007_2024.csv` (18-year trends: Groceries vs. Restaurants vs. All Food)
   - `usda_2024_aisle_farm_share.csv` (27 retail supermarket aisles grouped into 3 processing tiers)
   - `bls_monthly_grocery_wages_2015_2026.csv` (143 months × 7 core BLS series in **both Metric `$/kg`, `$/L` and US `$/lb`, `$/gal`**)
   - `bls_staples_2015_vs_2026_comparison.csv` (2015 Full-Year Avg vs. 2026 YTD Jan–Nov Avg)
   - `sample_50_basket_receipt_output.csv` (Exported sample $50.00 receipt)
2. `calculator/basket_calculator.py` — Run right out of the box after unzipping! Try:
   ```bash
   python calculator/basket_calculator.py --amount 50 --year 2024 --account Xf1100
   ```
   (Requires only `pandas`; works directly against `datasets/` with zero path edits.)
3. `powerbi_star_schema/` — 5 Dimension CSVs + 2 Fact CSVs (`52,301` fact rows, zero orphan keys) + `powerbi_model_spec.md` with copy-paste DAX measures.
4. `sql/` — Ready-to-use PostgreSQL (`01_postgres_views.sql`) and BigQuery (`02_bigquery_views.sql`) analytical views.
5. `charts/` — All 4 high-resolution **Itemized #02** charts (PNG) + the 4-slide vector **LinkedIn PDF Carousel**.

## Official Sources
- **USDA Economic Research Service (ERS):** Food Dollar Series (March 2026 release, Ag-FEDS benchmark, 2007–2024; retrieved via Virginia Open Data Portal official mirror).
- **U.S. Bureau of Labor Statistics (BLS Public API):** `CUUR0000SAF11` (Food at Home CPI), `CEU0500000003` (Avg Private Hourly Earnings), `APU0000708111` (Eggs), `APU0000702111` (White Bread), `APU0000709112` (Whole Milk), `APU0000FF1101` (Boneless Chicken Breast), `APU0000703112` (100% Ground Beef), Jan 2015 – Nov 2026.
