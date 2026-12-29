"""
Stage 3 (pace-construct) Repeatable ETL & Power BI Star-Schema Pipeline
Itemized #02: The $50 Grocery Basket (Farm to Checkout)
Author: Eddie Chihwai — Data Analyst (eddiechihwai.substack.com)

Run via [Bridge Concept] `uv` (a fast Python runner that handles packages automatically):
    uv run --with pandas --with openpyxl python src/build_datasets.py

Strictly reads from data/raw/ (never modifies raw source files) and writes:
  - 6 analytical CSVs to data/processed/
  - 7 Star-Schema CSVs (5 dimensions + 2 facts) to data/processed/powerbi/

All 5 signed-off Stage 2 cleaning rules are enforced and reconciled on stdout.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

# --- Paths & Constants ---
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
POWERBI_DIR = PROCESSED_DIR / "powerbi"

LB_TO_KG = 0.453592
GAL_TO_L = 3.78541

# Signed-off Stage 2 Rule 5: 7 core BLS series (100% complete in 2015 & 2026 YTD)
CORE_BLS_META: dict[str, dict[str, object]] = {
    "CUUR0000SAF11": {
        "series_name": "CPI-U: Food at Home (1982-84=100)",
        "series_group": "Macro Benchmark",
        "us_unit": "index",
        "metric_unit": "index",
        "unit_conversion_divisor": 1.0,
        "display_order": 1,
    },
    "CEU0500000003": {
        "series_name": "Avg Private Hourly Earnings",
        "series_group": "Macro Benchmark",
        "us_unit": "USD/hr",
        "metric_unit": "USD/hr",
        "unit_conversion_divisor": 1.0,
        "display_order": 2,
    },
    "APU0000708111": {
        "series_name": "Eggs, Grade A Large",
        "series_group": "Grocery Staple",
        "us_unit": "per dozen",
        "metric_unit": "per dozen",
        "unit_conversion_divisor": 1.0,
        "display_order": 3,
    },
    "APU0000702111": {
        "series_name": "White Pan Bread",
        "series_group": "Grocery Staple",
        "us_unit": "per lb",
        "metric_unit": "per kg",
        "unit_conversion_divisor": LB_TO_KG,
        "display_order": 4,
    },
    "APU0000709112": {
        "series_name": "Fresh Whole Milk",
        "series_group": "Grocery Staple",
        "us_unit": "per gal",
        "metric_unit": "per L",
        "unit_conversion_divisor": GAL_TO_L,
        "display_order": 5,
    },
    "APU0000FF1101": {
        "series_name": "Boneless Chicken Breast",
        "series_group": "Grocery Staple",
        "us_unit": "per lb",
        "metric_unit": "per kg",
        "unit_conversion_divisor": LB_TO_KG,
        "display_order": 6,
    },
    "APU0000703112": {
        "series_name": "100% Ground Beef",
        "series_group": "Grocery Staple",
        "us_unit": "per lb",
        "metric_unit": "per kg",
        "unit_conversion_divisor": LB_TO_KG,
        "display_order": 7,
    },
}

# Plain-English labels and macro buckets for USDA categories
INDUSTRY_META: dict[int, tuple[str, str, int]] = {
    1: ("All Industry Groups Total", "Total", 99),
    2: ("Farm Supplies & Inputs (Seeds, Feed, Fertilizer)", "Farm & Ag Inputs", 5),
    3: ("Crop Farming", "Farm & Ag Inputs", 7),
    4: ("Livestock Farming", "Farm & Ag Inputs", 6),
    5: ("Forestry, Fishing & Farm Services", "Farm & Ag Inputs", 12),
    6: ("Food Factories & Packaging", "Factory, Logistics & Overhead", 2),
    7: ("Trucking, Rail & Cold Storage", "Factory, Logistics & Overhead", 4),
    8: ("Wholesale Distributors", "Factory, Logistics & Overhead", 3),
    9: ("Supermarkets & Grocery Stores", "Supermarket Retail", 1),
    10: ("Ancillary Food Services", "Factory, Logistics & Overhead", 13),
    11: ("Electricity, Fuel & Gas", "Factory, Logistics & Overhead", 9),
    12: ("Banks, Loans & Insurance", "Factory, Logistics & Overhead", 8),
    13: ("Legal & Accounting Services", "Factory, Logistics & Overhead", 11),
    14: ("Marketing & Advertising", "Factory, Logistics & Overhead", 10),
    15: ("Total Food Dollars (Domestic + Imported)", "Total", 95),
    16: ("Domestic Food Dollars", "Total", 96),
    17: ("Farm Share (Gross Farm Value)", "Marketing Bill", 97),
    18: ("Marketing Share (Post-Farm Chain)", "Marketing Bill", 98),
    19: ("Imported Food Dollars", "Total", 94),
}

PRIMARY_FACTOR_PLAIN: dict[int, str] = {
    1: "Total (All Factors)",
    2: "Workers' Pay & Benefits",
    3: "Business Profit, Rent, Interest & Depreciation",
    4: "Taxes (Net of Farm Subsidies)",
    5: "Imported Inputs & Ingredients",
}

PROCESSING_TIER_MAP: dict[str, str] = {
    # Minimally Processed Staples
    "Xf1103": "Minimally Processed Staples",  # Beef
    "Xf1104": "Minimally Processed Staples",  # Pork
    "Xf1106": "Minimally Processed Staples",  # Poultry
    "Xf1107": "Minimally Processed Staples",  # Fish and seafood
    "Xf1108": "Minimally Processed Staples",  # Fresh milk
    "Xf1110": "Minimally Processed Staples",  # Fresh eggs
    "Xf1113": "Minimally Processed Staples",  # Fresh fruits
    "Xf1114": "Minimally Processed Staples",  # Fresh vegetables
    "Xf1122": "Minimally Processed Staples",  # Tree nuts and peanuts
    # Moderately Processed
    "Xf1105": "Moderately Processed",  # Other meats
    "Xf1109": "Moderately Processed",  # Processed dairy products
    "Xf1111": "Moderately Processed",  # Processed eggs
    "Xf1112": "Moderately Processed",  # Fats and oils
    "Xf1115": "Moderately Processed",  # Canned, frozen, and dried fruits and vegetables
    "Xf1121": "Moderately Processed",  # Dry, condensed, and evaporated dairy
    "Xf1123": "Moderately Processed",  # Fresh cut produce plus grab-and-go
    "Xf1125": "Moderately Processed",  # Fruit and vegetable juices
    "Xf1127": "Moderately Processed",  # Coffee, tea, and beverage materials
    # Highly Processed & Packaged
    "Xf1101": "Highly Processed & Packaged",  # Cereals
    "Xf1102": "Highly Processed & Packaged",  # Bakery products
    "Xf1116": "Highly Processed & Packaged",  # Sugar and sweets
    "Xf1117": "Highly Processed & Packaged",  # Snack foods
    "Xf1118": "Highly Processed & Packaged",  # Frozen prepared foods
    "Xf1119": "Highly Processed & Packaged",  # Processed fruit/veg canning & drying
    "Xf1120": "Highly Processed & Packaged",  # Seasonings, sauces, and dressings
    "Xf1124": "Highly Processed & Packaged",  # Miscellaneous foods and ingredients
    "Xf1128": "Highly Processed & Packaged",  # Soft drinks and bottled water
}


def sha256_file(path: Path) -> str:
    """Compute SHA-256 checksum to confirm immutable raw files stay untouched."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_usda_outputs() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Apply Rules 1-3 to the raw USDA Food Dollar workbook and emit processed CSVs."""
    usda_path = RAW_DIR / "usda_food_dollar_nominal_2007_2024.xlsx"
    print(f"\n[USDA] Reading raw file: {usda_path.name}")
    print(f"       SHA-256: {sha256_file(usda_path)}")

    # Rule 1: Read Data sheet with header=1 (skips row-0 title banner)
    df_raw = pd.read_excel(usda_path, sheet_name="Data", header=1)
    raw_rows = len(df_raw)
    print(f"       Raw rows loaded (header=1): {raw_rows:,}")

    # Filter strictly to Type == 'Food' (excludes Alcohol accounts)
    df_food = df_raw[df_raw["Type"] == "Food"].copy()
    print(f"       After Type == 'Food' filter: {len(df_food):,} rows (dropped {raw_rows - len(df_food):,} Alcohol rows)")

    # Standardize column names & exact types
    df_clean = df_food.rename(
        columns={
            "Year": "year",
            "Type": "food_type",
            "Channel": "channel",
            "Aggregation": "aggregation",
            "Account": "account_code",
            "AccountName": "account_name",
            "Concept": "concept",
            "Category": "category_id",
            "CategoryName": "category_name",
            "ValueType": "value_type_id",
            "ValueTypeDesc": "value_type_desc",
            "Unit": "unit",
            "Value": "value",
        }
    )

    df_clean["year"] = df_clean["year"].astype(int)
    df_clean["category_id"] = df_clean["category_id"].astype(int)
    df_clean["value_type_id"] = df_clean["value_type_id"].astype(int)
    df_clean["value"] = pd.to_numeric(df_clean["value"], errors="coerce")

    # Derived $50 basket equivalent only for cents-per-dollar rows
    df_clean["usd_per_50_basket"] = np.where(
        df_clean["unit"] == "Cents per domestic food dollar",
        (df_clean["value"] / 100.0) * 50.0,
        np.nan,
    )

    # Rule 2: Flag true supermarket retail aisles (excludes Xf1126: Food consumed on farms)
    df_clean["is_retail_aisle"] = (
        (df_clean["channel"] == "Food-at-home")
        & (df_clean["aggregation"] == "Detail")
        & (df_clean["account_code"] != "Xf1126")
    )

    # Audit composite PK uniqueness & Food-at-home nulls
    pk_cols = ["year", "food_type", "channel", "aggregation", "account_code", "concept", "category_id", "value_type_id", "unit"]
    pk_dupes = int(df_clean.duplicated(subset=pk_cols).sum())
    fah_nulls = int(df_clean.loc[df_clean["channel"] == "Food-at-home", "value"].isna().sum())
    neg_taxes = int((df_clean["value"] < 0).sum())
    retail_aisle_count = int(df_clean.loc[df_clean["is_retail_aisle"], "account_code"].nunique())
    print(f"       Composite PK duplicates: {pk_dupes}")
    print(f"       Food-at-home nulls: {fah_nulls}")
    print(f"       Negative rows retained (Rule 3 — net farm subsidies): {neg_taxes:,}")
    print(f"       Retail supermarket aisles flagged (excl. Xf1126): {retail_aisle_count}")
    assert pk_dupes == 0, "Composite PK duplicates found in usda_food_dollar_clean!"
    assert fah_nulls == 0, "Unexpected nulls in Food-at-home rows!"
    assert retail_aisle_count == 27, f"Expected 27 retail aisles, got {retail_aisle_count}"

    # 1. Master clean table
    df_clean.to_csv(PROCESSED_DIR / "usda_food_dollar_clean.csv", index=False)

    # 2. 2024 Food-at-home $50 Receipt Breakdown (13 industry groups + 4 primary factors)
    fah_2024 = df_clean[
        (df_clean["year"] == 2024)
        & (df_clean["account_code"] == "Xf1100")
        & (df_clean["unit"] == "Cents per domestic food dollar")
    ].copy()

    ig_tot = (
        fah_2024[(fah_2024["concept"] == "Industry group bill") & (fah_2024["category_id"] != 1)][
            ["year", "category_id", "category_name", "value", "usd_per_50_basket"]
        ]
        .rename(columns={"category_name": "industry_group", "value": "cents_per_dollar"})
        .copy()
    )

    pf_piv = (
        fah_2024[fah_2024["concept"] == "Industry group by primary factor"]
        .pivot(index="category_id", columns="value_type_desc", values="value")
        .rename(
            columns={
                "Salary and benefits": "salary_benefits_cents",
                "Property income": "property_income_cents",
                "Output taxes": "output_taxes_cents",
                "Imported inputs": "imported_inputs_cents",
            }
        )
        .reset_index()
    )

    receipt_2024 = ig_tot.merge(pf_piv, on="category_id", how="inner")
    receipt_2024["plain_english_group"] = receipt_2024["category_id"].map(lambda k: INDUSTRY_META[k][0])
    receipt_2024["macro_bucket"] = receipt_2024["category_id"].map(lambda k: INDUSTRY_META[k][1])
    for col_base in ["salary_benefits", "property_income", "output_taxes", "imported_inputs"]:
        receipt_2024[f"{col_base}_usd_50"] = (receipt_2024[f"{col_base}_cents"] / 100.0 * 50.0).round(2)

    receipt_2024 = receipt_2024[
        [
            "year",
            "category_id",
            "industry_group",
            "plain_english_group",
            "macro_bucket",
            "cents_per_dollar",
            "usd_per_50_basket",
            "salary_benefits_cents",
            "property_income_cents",
            "output_taxes_cents",
            "imported_inputs_cents",
            "salary_benefits_usd_50",
            "property_income_usd_50",
            "output_taxes_usd_50",
            "imported_inputs_usd_50",
        ]
    ].sort_values("cents_per_dollar", ascending=False).reset_index(drop=True)
    receipt_2024["usd_per_50_basket"] = receipt_2024["usd_per_50_basket"].round(2)
    receipt_2024.to_csv(PROCESSED_DIR / "usda_2024_receipt_50_basket.csv", index=False)

    # 3. Multi-year Farm Share & Factor Trends (2007-2024 x 3 channels = 54 rows)
    totals = df_clean[df_clean["aggregation"].isin(["Channel total", "Type total"])].copy()
    cents_tot = totals[totals["unit"] == "Cents per domestic food dollar"]

    mb_piv = (
        cents_tot[cents_tot["concept"] == "Marketing bill"]
        .pivot(index=["year", "channel"], columns="category_name", values="value")
        .rename(columns={"Farm share": "farm_share_cents", "Marketing share": "marketing_share_cents"})
        .reset_index()
    )
    pf_tot_piv = (
        cents_tot[cents_tot["concept"] == "Primary factor bill"]
        .pivot(index=["year", "channel"], columns="value_type_desc", values="value")
        .rename(
            columns={
                "Salary and benefits": "salary_benefits_cents",
                "Property income": "property_income_cents",
                "Output taxes": "output_taxes_cents",
                "Imported inputs": "imported_inputs_cents",
            }
        )
        .reset_index()
    )
    spend_piv = (
        totals[(totals["unit"] == "Million U.S. dollars") & (totals["concept"] == "Total spending")]
        .pivot(index=["year", "channel"], columns="category_name", values="value")
        .rename(
            columns={
                "Domestic food dollars": "domestic_spending_million_usd",
                "Imported food dollars": "imported_spending_million_usd",
                "Total food dollars": "total_spending_million_usd",
            }
        )
        .reset_index()
    )

    trends = (
        mb_piv.merge(pf_tot_piv, on=["year", "channel"], how="inner")
        .merge(spend_piv, on=["year", "channel"], how="inner")
        .sort_values(["channel", "year"])
        .reset_index(drop=True)
    )
    trends["farm_usd_per_50"] = (trends["farm_share_cents"] / 100.0 * 50.0).round(2)
    trends["marketing_usd_per_50"] = (trends["marketing_share_cents"] / 100.0 * 50.0).round(2)
    trends = trends[
        [
            "year",
            "channel",
            "farm_share_cents",
            "marketing_share_cents",
            "farm_usd_per_50",
            "marketing_usd_per_50",
            "salary_benefits_cents",
            "property_income_cents",
            "output_taxes_cents",
            "imported_inputs_cents",
            "domestic_spending_million_usd",
            "imported_spending_million_usd",
            "total_spending_million_usd",
        ]
    ]
    trends.to_csv(PROCESSED_DIR / "usda_farm_share_trends_2007_2024.csv", index=False)

    # 4. 2024 Supermarket Aisle Farm Share (27 retail aisles, excluding Xf1126)
    aisle_2024_src = df_clean[(df_clean["year"] == 2024) & (df_clean["is_retail_aisle"])].copy()
    aisle_cents = aisle_2024_src[aisle_2024_src["unit"] == "Cents per domestic food dollar"]

    aisle_mb = (
        aisle_cents[aisle_cents["concept"] == "Marketing bill"]
        .pivot(index=["year", "account_code", "account_name"], columns="category_name", values="value")
        .rename(columns={"Farm share": "farm_share_cents", "Marketing share": "marketing_share_cents"})
        .reset_index()
        .rename(columns={"account_name": "aisle_name"})
    )
    aisle_ig = (
        aisle_cents[
            (aisle_cents["concept"] == "Industry group bill")
            & (aisle_cents["category_name"].isin(["Food processing", "Food retail"]))
        ]
        .pivot(index="account_code", columns="category_name", values="value")
        .rename(columns={"Food processing": "food_processing_cents", "Food retail": "food_retail_cents"})
        .reset_index()
    )
    aisle_spend = (
        aisle_2024_src[
            (aisle_2024_src["unit"] == "Million U.S. dollars")
            & (aisle_2024_src["concept"] == "Total spending")
            & (aisle_2024_src["category_name"] == "Domestic food dollars")
        ][["account_code", "value"]]
        .rename(columns={"value": "domestic_spending_million_usd"})
    )

    aisles = (
        aisle_mb.merge(aisle_ig, on="account_code", how="inner")
        .merge(aisle_spend, on="account_code", how="inner")
        .sort_values("farm_share_cents", ascending=False)
        .reset_index(drop=True)
    )
    aisles["processing_tier"] = aisles["account_code"].map(PROCESSING_TIER_MAP)
    aisles["farm_usd_per_50"] = (aisles["farm_share_cents"] / 100.0 * 50.0).round(2)
    aisles["marketing_usd_per_50"] = (aisles["marketing_share_cents"] / 100.0 * 50.0).round(2)
    aisles = aisles[
        [
            "year",
            "account_code",
            "aisle_name",
            "processing_tier",
            "farm_share_cents",
            "marketing_share_cents",
            "farm_usd_per_50",
            "marketing_usd_per_50",
            "food_processing_cents",
            "food_retail_cents",
            "domestic_spending_million_usd",
        ]
    ]
    aisles.to_csv(PROCESSED_DIR / "usda_2024_aisle_farm_share.csv", index=False)

    # Control total logging
    fah24_row = trends[(trends["year"] == 2024) & (trends["channel"] == "Food-at-home")].iloc[0]
    print(f"       [Control] 2024 Food-at-Home Farm Share: {fah24_row['farm_share_cents']:.1f}¢ (${fah24_row['farm_usd_per_50']:.2f} / $50)")
    print(f"       [Control] 2024 Food-at-Home Mktg Share: {fah24_row['marketing_share_cents']:.1f}¢ (${fah24_row['marketing_usd_per_50']:.2f} / $50)")
    print(f"       [Control] 2024 Industry Group Sum (13): {receipt_2024['cents_per_dollar'].sum():.1f}¢ (${receipt_2024['usd_per_50_basket'].sum():.2f})")
    print(f"       [Control] 2024 Primary Factor Sum (4):  {receipt_2024[['salary_benefits_cents','property_income_cents','output_taxes_cents','imported_inputs_cents']].sum().sum():.1f}¢")

    return df_clean, {"receipt_2024": receipt_2024, "trends": trends, "aisles": aisles}


def build_bls_outputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply Rules 4-5 to raw BLS JSON files (with utf-8-sig for BOM) and emit processed CSVs."""
    json_files = [
        RAW_DIR / "bls_grocery_2015_2024.json",
        RAW_DIR / "bls_grocery_2025_2026.json",
    ]
    print("\n[BLS] Reading raw JSON files (encoding='utf-8-sig' to strip PowerShell UTF-8 BOM)")

    rows = []
    for jf in json_files:
        payload = json.loads(jf.read_text(encoding="utf-8-sig"))
        for series in payload["Results"]["series"]:
            sid = series["seriesID"]
            if sid not in CORE_BLS_META:
                continue  # Rule 5: Keep only 7 core series in Stage 3 outputs
            meta = CORE_BLS_META[sid]
            for obs in series["data"]:
                period = obs["period"]
                if not period.startswith("M") or period == "M13":
                    continue
                year = int(obs["year"])
                month = int(period[1:])
                raw_val = pd.to_numeric(obs["value"], errors="coerce")  # Rule 4: '-' -> NaN
                rows.append(
                    {
                        "date": f"{year:04d}-{month:02d}-01",
                        "year": year,
                        "month": month,
                        "series_id": sid,
                        "series_name": meta["series_name"],
                        "series_group": meta["series_group"],
                        "us_unit": meta["us_unit"],
                        "metric_unit": meta["metric_unit"],
                        "unit_conversion_divisor": float(meta["unit_conversion_divisor"]),
                        "raw_value": raw_val,
                    }
                )

    df_bls = pd.DataFrame(rows).sort_values(["series_id", "date"]).reset_index(drop=True)
    dupes = int(df_bls.duplicated(subset=["series_id", "date"]).sum())
    print(f"       Core BLS rows (7 series x 143 months): {len(df_bls):,} | Key duplicates: {dupes}")
    assert len(df_bls) == 1001, f"Expected 1,001 BLS rows, got {len(df_bls)}"
    assert dupes == 0, "Duplicate (series_id, date) rows in BLS data!"

    # Join monthly Avg Private Hourly Earnings onto every row
    wages = df_bls[df_bls["series_id"] == "CEU0500000003"][["date", "raw_value"]].rename(
        columns={"raw_value": "hourly_wage_usd"}
    )
    df_bls = df_bls.merge(wages, on="date", how="inner")

    is_staple = df_bls["series_group"] == "Grocery Staple"
    df_bls["price_us"] = np.where(is_staple, df_bls["raw_value"], np.nan)
    df_bls["price_metric"] = np.where(
        is_staple, df_bls["raw_value"] / df_bls["unit_conversion_divisor"], np.nan
    )
    df_bls["work_minutes_us"] = np.where(
        is_staple, (df_bls["price_us"] / df_bls["hourly_wage_usd"]) * 60.0, np.nan
    )
    df_bls["work_minutes_metric"] = np.where(
        is_staple, (df_bls["price_metric"] / df_bls["hourly_wage_usd"]) * 60.0, np.nan
    )

    df_bls_out = df_bls[
        [
            "date",
            "year",
            "month",
            "series_id",
            "series_name",
            "series_group",
            "us_unit",
            "metric_unit",
            "raw_value",
            "price_us",
            "price_metric",
            "hourly_wage_usd",
            "work_minutes_us",
            "work_minutes_metric",
        ]
    ].copy()
    df_bls_out.to_csv(PROCESSED_DIR / "bls_monthly_grocery_wages_2015_2026.csv", index=False)

    # 2015 Full-Year Avg vs. 2026 YTD Avg (Jan-Nov 2026) comparison for the 5 staples
    df_2015 = df_bls_out[df_bls_out["year"] == 2015]
    df_2026 = df_bls_out[df_bls_out["year"] == 2026]
    wage_2015 = float(df_2015.loc[df_2015["series_id"] == "CEU0500000003", "raw_value"].mean())
    wage_2026 = float(df_2026.loc[df_2026["series_id"] == "CEU0500000003", "raw_value"].mean())
    cpi_2015 = float(df_2015.loc[df_2015["series_id"] == "CUUR0000SAF11", "raw_value"].mean())
    cpi_2026 = float(df_2026.loc[df_2026["series_id"] == "CUUR0000SAF11", "raw_value"].mean())

    staple_ids = ["APU0000708111", "APU0000702111", "APU0000709112", "APU0000FF1101", "APU0000703112"]
    comp_rows = []
    for sid in staple_ids:
        meta = CORE_BLS_META[sid]
        divisor = float(meta["unit_conversion_divisor"])
        s_all = df_bls_out[(df_bls_out["series_id"] == sid) & df_bls_out["price_us"].notna()]
        s_15 = df_2015[df_2015["series_id"] == sid]
        s_26 = df_2026[df_2026["series_id"] == sid]

        p15_us = float(s_15["price_us"].mean())
        p26_us = float(s_26["price_us"].mean())
        p15_met = p15_us / divisor
        p26_met = p26_us / divisor

        # Stage 1 & 2 signed-off formula: (avg shelf price / avg hourly wage) * 60
        m15_us = (p15_us / wage_2015) * 60.0
        m26_us = (p26_us / wage_2026) * 60.0

        peak_idx = s_all["price_us"].idxmax()
        peak_row = s_all.loc[peak_idx]

        comp_rows.append(
            {
                "series_id": sid,
                "staple_name": meta["series_name"],
                "us_unit": meta["us_unit"],
                "metric_unit": meta["metric_unit"],
                "months_2015": int(s_15["price_us"].notna().sum()),
                "months_2026_ytd": int(s_26["price_us"].notna().sum()),
                "price_2015_us": round(p15_us, 4),
                "price_2026_ytd_us": round(p26_us, 4),
                "price_2015_metric": round(p15_met, 4),
                "price_2026_ytd_metric": round(p26_met, 4),
                "nominal_change_pct": round((p26_us / p15_us - 1.0) * 100.0, 2),
                "wage_2015_usd_hr": round(wage_2015, 4),
                "wage_2026_ytd_usd_hr": round(wage_2026, 4),
                "work_mins_2015_us": round(m15_us, 4),
                "work_mins_2026_ytd_us": round(m26_us, 4),
                "work_mins_diff": round(m26_us - m15_us, 4),
                "work_mins_change_pct": round((m26_us / m15_us - 1.0) * 100.0, 2),
                "cpi_2015_avg": round(cpi_2015, 3),
                "cpi_2026_ytd_avg": round(cpi_2026, 3),
                "peak_price_us_2015_2026": round(float(peak_row["price_us"]), 3),
                "peak_month_2015_2026": str(peak_row["date"])[:7],
            }
        )

    df_comp = pd.DataFrame(comp_rows)
    df_comp.to_csv(PROCESSED_DIR / "bls_staples_2015_vs_2026_comparison.csv", index=False)

    print(f"       [Control] Avg Wage: 2015 = ${wage_2015:.2f}/hr -> 2026 YTD = ${wage_2026:.2f}/hr (+{(wage_2026/wage_2015-1)*100:.1f}%)")
    print(f"       [Control] Food-at-Home CPI: 2015 = {cpi_2015:.1f} -> 2026 YTD = {cpi_2026:.1f} (+{(cpi_2026/cpi_2015-1)*100:.1f}%)")
    print(f"       [Control] 5-Staple Basket: 2015 = ${df_comp['price_2015_us'].sum():.2f} ({df_comp['work_mins_2015_us'].sum():.2f} mins) -> 2026 YTD = ${df_comp['price_2026_ytd_us'].sum():.2f} ({df_comp['work_mins_2026_ytd_us'].sum():.2f} mins)")

    return df_bls_out, df_comp


def build_powerbi_star_schema(df_usda_clean: pd.DataFrame, df_bls_clean: pd.DataFrame) -> None:
    """Export 5 dimensions + 2 facts with strict 1-to-many PK/FK integrity."""
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    print("\n[Power BI] Building Star-Schema CSVs in data/processed/powerbi/")

    # 1. dim_date (240 monthly rows: 2007-01-01 to 2026-12-01)
    dates = pd.date_range("2007-01-01", "2026-12-01", freq="MS")

    def era_label(y: int) -> str:
        if y <= 2010:
            return "2007-2010: Financial Crisis & Recovery"
        if y <= 2019:
            return "2011-2019: Pre-COVID Decade"
        if y <= 2021:
            return "2020-2021: COVID-19 Shock"
        if y <= 2024:
            return "2022-2024: Inflation Wave"
        return "2025-2026: Post-Peak Normalization"

    dim_date = pd.DataFrame(
        {
            "date_key": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": "Q" + dates.quarter.astype(str),
            "month_num": dates.month,
            "month_name": dates.strftime("%b"),
            "year_month": dates.strftime("%Y-%m"),
            "is_annual_anchor": dates.month == 1,
            "comparison_period": np.where(
                dates.year == 2015,
                "2015 Full Year",
                np.where((dates.year == 2026) & (dates.month <= 11), "2026 YTD (Jan-Nov)", "Other"),
            ),
            "era_label": [era_label(int(y)) for y in dates.year],
        }
    )
    dim_date.to_csv(POWERBI_DIR / "dim_date.csv", index=False)

    # 2. dim_usda_account
    dim_account = (
        df_usda_clean[["account_code", "account_name", "channel", "aggregation", "is_retail_aisle"]]
        .drop_duplicates()
        .sort_values("account_code")
        .reset_index(drop=True)
    )
    dim_account["processing_tier"] = dim_account["account_code"].map(PROCESSING_TIER_MAP).fillna("Not a Retail Aisle")
    dim_account.to_csv(POWERBI_DIR / "dim_usda_account.csv", index=False)

    # 3. dim_industry_category (canonicalize IDs 17/18 where USDA labels cents as 'share' and $M as 'value')
    dim_cat = (
        df_usda_clean[["category_id", "category_name"]]
        .drop_duplicates()
        .assign(
            category_name=lambda d: d["category_id"].map({17: "Farm share", 18: "Marketing share"}).fillna(d["category_name"])
        )
        .drop_duplicates(subset=["category_id"])
        .sort_values("category_id")
        .reset_index(drop=True)
    )
    dim_cat["plain_english_name"] = dim_cat["category_id"].map(lambda k: INDUSTRY_META[k][0])
    dim_cat["macro_bucket"] = dim_cat["category_id"].map(lambda k: INDUSTRY_META[k][1])
    dim_cat["is_industry_detail"] = dim_cat["category_id"].between(2, 14)
    dim_cat["display_order"] = dim_cat["category_id"].map(lambda k: INDUSTRY_META[k][2])
    dim_cat.to_csv(POWERBI_DIR / "dim_industry_category.csv", index=False)

    # 4. dim_primary_factor
    dim_pf = (
        df_usda_clean[["value_type_id", "value_type_desc"]]
        .drop_duplicates()
        .sort_values("value_type_id")
        .reset_index(drop=True)
    )
    dim_pf["plain_english_factor"] = dim_pf["value_type_id"].map(PRIMARY_FACTOR_PLAIN)
    dim_pf["is_factor_component"] = dim_pf["value_type_id"].isin([2, 3, 4, 5])
    dim_pf.to_csv(POWERBI_DIR / "dim_primary_factor.csv", index=False)

    # 5. dim_bls_series
    dim_bls = pd.DataFrame(
        [
            {"series_id": sid, **meta}
            for sid, meta in CORE_BLS_META.items()
        ]
    ).sort_values("display_order").reset_index(drop=True)
    dim_bls.to_csv(POWERBI_DIR / "dim_bls_series.csv", index=False)

    # 6. fact_usda_food_dollar (pivot the 2 Unit values into separate measure columns -> 51,300 rows)
    grain_cols = ["year", "account_code", "concept", "category_id", "value_type_id"]
    fact_usda = (
        df_usda_clean.set_index(grain_cols + ["unit"])["value"]
        .unstack("unit")
        .reset_index()
        .rename(
            columns={
                "Cents per domestic food dollar": "cents_per_food_dollar",
                "Million U.S. dollars": "million_usd",
            }
        )
    )
    fact_usda.columns.name = None
    fact_usda["date_key"] = fact_usda["year"].astype(str) + "-01-01"
    fact_usda["usd_per_50_basket"] = (fact_usda["cents_per_food_dollar"] / 100.0 * 50.0).round(4)
    fact_usda = fact_usda[
        [
            "date_key",
            "year",
            "account_code",
            "concept",
            "category_id",
            "value_type_id",
            "cents_per_food_dollar",
            "usd_per_50_basket",
            "million_usd",
        ]
    ].sort_values(["year", "account_code", "concept", "category_id", "value_type_id"]).reset_index(drop=True)
    fact_usda.to_csv(POWERBI_DIR / "fact_usda_food_dollar.csv", index=False)

    # 7. fact_bls_grocery_monthly (1,001 rows)
    fact_bls = df_bls_clean.rename(columns={"date": "date_key"})[
        [
            "date_key",
            "series_id",
            "raw_value",
            "price_us",
            "price_metric",
            "hourly_wage_usd",
            "work_minutes_us",
            "work_minutes_metric",
        ]
    ].copy()
    fact_bls.to_csv(POWERBI_DIR / "fact_bls_grocery_monthly.csv", index=False)

    # Integrity checks
    checks = [
        ("dim_date", dim_date, "date_key"),
        ("dim_usda_account", dim_account, "account_code"),
        ("dim_industry_category", dim_cat, "category_id"),
        ("dim_primary_factor", dim_pf, "value_type_id"),
        ("dim_bls_series", dim_bls, "series_id"),
    ]
    for name, df_d, pk in checks:
        assert df_d[pk].isna().sum() == 0, f"Null PK in {name}.{pk}"
        assert df_d[pk].duplicated().sum() == 0, f"Duplicate PK in {name}.{pk}"
        print(f"       {name:24s} | {len(df_d):6,} rows | PK={pk} (0 nulls, 0 dupes)")

    assert fact_usda.duplicated(subset=["date_key", "account_code", "concept", "category_id", "value_type_id"]).sum() == 0
    assert fact_bls.duplicated(subset=["date_key", "series_id"]).sum() == 0
    assert set(fact_usda["date_key"]).issubset(set(dim_date["date_key"]))
    assert set(fact_usda["account_code"]).issubset(set(dim_account["account_code"]))
    assert set(fact_usda["category_id"]).issubset(set(dim_cat["category_id"]))
    assert set(fact_usda["value_type_id"]).issubset(set(dim_pf["value_type_id"]))
    assert set(fact_bls["date_key"]).issubset(set(dim_date["date_key"]))
    assert set(fact_bls["series_id"]).issubset(set(dim_bls["series_id"]))
    print(f"       {'fact_usda_food_dollar':24s} | {len(fact_usda):6,} rows | 0 dupes, 0 orphan FKs")
    print(f"       {'fact_bls_grocery_monthly':24s} | {len(fact_bls):6,} rows | 0 dupes, 0 orphan FKs")


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    print("=" * 72)
    print("ITEMIZED #02 — STAGE 3 ETL & STAR-SCHEMA BUILD")
    print("=" * 72)
    df_usda_clean, _ = build_usda_outputs()
    df_bls_clean, _ = build_bls_outputs()
    build_powerbi_star_schema(df_usda_clean, df_bls_clean)
    print("\nBuild complete. All control checks passed.")


if __name__ == "__main__":
    main()
