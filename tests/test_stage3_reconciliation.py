"""
Automated Stage 3 Accuracy & Reconciliation Test Suite
Itemized #02: The $50 Grocery Basket (Farm to Checkout)

Run:
    uv run --with pytest --with pandas python -m pytest tests/test_stage3_reconciliation.py -v
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.basket_calculator import calculate_basket_receipt, calculate_custom_aisle_basket

RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
POWERBI_DIR = PROCESSED_DIR / "powerbi"

EXPECTED_HASHES = {
    "usda_food_dollar_nominal_2007_2024.xlsx": "e94ce877205c59c6044ceaa2c394fac76e691c1877e48122beb6d2c1993662fd",
    "usda_food_dollar_codebook.csv": "e3e725d8df46d02d71cdbd68bb2ce4c812138f3f1b899cf2464b3815f3672777",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# --- 1. Raw Data Immutability ---
def test_raw_files_immutable():
    for fname, expected_hex in EXPECTED_HASHES.items():
        path = RAW_DIR / fname
        assert path.exists(), f"Missing raw file: {path}"
        assert _sha256(path) == expected_hex, f"Raw file checksum changed for {fname}!"
    assert (RAW_DIR / "bls_grocery_2015_2024.json").exists()
    assert (RAW_DIR / "bls_grocery_2025_2026.json").exists()


# --- 2. USDA Clean Table Integrity ---
def test_usda_clean_integrity():
    df = pd.read_csv(PROCESSED_DIR / "usda_food_dollar_clean.csv")
    assert len(df) == 102_600
    pk = ["year", "food_type", "channel", "aggregation", "account_code", "concept", "category_id", "value_type_id", "unit"]
    assert df.duplicated(subset=pk).sum() == 0
    assert df.loc[df["channel"] == "Food-at-home", "value"].isna().sum() == 0
    # Rule 3: Negative output taxes retained (net farm subsidies)
    assert (df["value"] < 0).sum() > 0
    # Rule 2: Xf1126 excluded from retail aisles (27 retail aisles remain)
    aisles = pd.read_csv(PROCESSED_DIR / "usda_2024_aisle_farm_share.csv")
    assert len(aisles) == 27
    assert "Xf1126" not in set(aisles["account_code"])


# --- 3. 2024 $50 Basket Math Reconciliation ---
def test_usda_2024_reconciliation():
    trends = pd.read_csv(PROCESSED_DIR / "usda_farm_share_trends_2007_2024.csv")
    assert len(trends) == 54  # 18 years x 3 channels

    fah24 = trends[(trends["year"] == 2024) & (trends["channel"] == "Food-at-home")].iloc[0]
    assert np.isclose(fah24["farm_share_cents"], 18.5, atol=1e-6)
    assert np.isclose(fah24["marketing_share_cents"], 81.5, atol=1e-6)
    assert np.isclose(fah24["farm_share_cents"] + fah24["marketing_share_cents"], 100.0, atol=1e-6)
    assert np.isclose(fah24["farm_usd_per_50"], 9.25, atol=1e-6)
    assert np.isclose(fah24["marketing_usd_per_50"], 40.75, atol=1e-6)
    assert np.isclose(fah24["salary_benefits_cents"], 47.2, atol=1e-6)

    receipt = pd.read_csv(PROCESSED_DIR / "usda_2024_receipt_50_basket.csv")
    assert len(receipt) == 13
    assert np.isclose(receipt["cents_per_dollar"].sum(), 100.1, atol=1e-6)
    assert np.isclose(receipt["usd_per_50_basket"].sum(), 50.05, atol=1e-6)
    # 52-cell matrix (13 stages x 4 factors) rounded to 1 decimal place sums to 99.8c (-0.2c rounding drift)
    pf_matrix_sum = receipt[["salary_benefits_cents", "property_income_cents", "output_taxes_cents", "imported_inputs_cents"]].sum().sum()
    assert np.isclose(pf_matrix_sum, 99.8, atol=0.05)

    # Top-level 4-row Primary factor bill sums to 100.1c ($50.05)
    df_clean = pd.read_csv(PROCESSED_DIR / "usda_food_dollar_clean.csv")
    pf_top_sum = df_clean[
        (df_clean["year"] == 2024)
        & (df_clean["account_code"] == "Xf1100")
        & (df_clean["concept"] == "Primary factor bill")
        & (df_clean["unit"] == "Cents per domestic food dollar")
    ]["value"].sum()
    assert np.isclose(pf_top_sum, 100.1, atol=1e-6)

    # Multi-year Industry Group reconciliation (all 18 years within +/-0.2 cents of 100.0)
    ig_yearly = (
        df_clean[
            (df_clean["account_code"] == "Xf1100")
            & (df_clean["concept"] == "Industry group bill")
            & (df_clean["category_id"] != 1)
            & (df_clean["unit"] == "Cents per domestic food dollar")
        ]
        .groupby("year")["value"]
        .sum()
    )
    assert len(ig_yearly) == 18
    assert ((ig_yearly - 100.0).abs().round(6) <= 0.2).all(), f"Out-of-tolerance sum:\n{ig_yearly}"


# --- 4. BLS Clean Table & Comparison Math ---
def test_bls_clean_and_comparison():
    bls = pd.read_csv(PROCESSED_DIR / "bls_monthly_grocery_wages_2015_2026.csv")
    assert len(bls) == 1_001  # 143 months x 7 core series
    assert bls.duplicated(subset=["series_id", "date"]).sum() == 0

    # Rule 4: Oct 2025 '-' converted to NaN for CPI + 5 staples, non-null for hourly wage
    oct25 = bls[bls["date"] == "2025-10-01"]
    assert len(oct25) == 7
    assert oct25.loc[oct25["series_id"] == "CEU0500000003", "raw_value"].notna().all()
    assert oct25.loc[oct25["series_id"] != "CEU0500000003", "raw_value"].isna().all()

    # 2015 (12 months) and 2026 YTD (11 months) 100% complete across all 7 core series
    for sid, grp in bls.groupby("series_id"):
        assert grp.loc[grp["year"] == 2015, "raw_value"].notna().sum() == 12, f"{sid} missing 2015 months"
        assert grp.loc[grp["year"] == 2026, "raw_value"].notna().sum() == 11, f"{sid} missing 2026 months"

    # Verify work-minute formula & unit conversions on monthly rows
    staples = bls[bls["series_group"] == "Grocery Staple"].dropna(subset=["price_us"])
    expected_mins = (staples["price_us"] / staples["hourly_wage_usd"]) * 60.0
    assert np.allclose(staples["work_minutes_us"], expected_mins, atol=1e-6)

    lb_rows = staples[staples["us_unit"] == "per lb"]
    assert np.allclose(lb_rows["price_metric"], lb_rows["price_us"] / 0.453592, atol=1e-6)
    gal_rows = staples[staples["us_unit"] == "per gal"]
    assert np.allclose(gal_rows["price_metric"], gal_rows["price_us"] / 3.78541, atol=1e-6)

    # Verify comparison summary benchmarks
    comp = pd.read_csv(PROCESSED_DIR / "bls_staples_2015_vs_2026_comparison.csv")
    assert len(comp) == 5
    assert np.isclose(comp["wage_2015_usd_hr"].iloc[0], 25.01, atol=0.02)
    assert np.isclose(comp["wage_2026_ytd_usd_hr"].iloc[0], 37.62, atol=0.02)
    assert np.isclose(comp["price_2015_us"].sum(), 14.91, atol=0.02)
    assert np.isclose(comp["price_2026_ytd_us"].sum(), 19.26, atol=0.02)
    assert np.isclose(comp["work_mins_2015_us"].sum(), 35.75, atol=0.1)
    assert np.isclose(comp["work_mins_2026_ytd_us"].sum(), 30.71, atol=0.1)
    egg_row = comp[comp["series_id"] == "APU0000708111"].iloc[0]
    assert np.isclose(egg_row["peak_price_us_2015_2026"], 6.227, atol=0.01)


# --- 5. Power BI Star-Schema 1 -> * Integrity ---
def test_powerbi_star_schema_integrity():
    dim_specs = [
        ("dim_date.csv", "date_key", 240),
        ("dim_usda_account.csv", "account_code", None),
        ("dim_industry_category.csv", "category_id", 19),
        ("dim_primary_factor.csv", "value_type_id", 5),
        ("dim_bls_series.csv", "series_id", 7),
    ]
    dims = {}
    for fname, pk, expected_rows in dim_specs:
        d = pd.read_csv(POWERBI_DIR / fname)
        assert d[pk].isna().sum() == 0, f"Null PK in {fname}"
        assert d[pk].duplicated().sum() == 0, f"Duplicate PK in {fname}"
        if expected_rows is not None:
            assert len(d) == expected_rows, f"Unexpected row count in {fname}: {len(d)}"
        dims[fname] = set(d[pk])

    f_usda = pd.read_csv(POWERBI_DIR / "fact_usda_food_dollar.csv")
    assert len(f_usda) == 51_300
    assert f_usda.duplicated(subset=["date_key", "account_code", "concept", "category_id", "value_type_id"]).sum() == 0
    assert set(f_usda["date_key"]).issubset(dims["dim_date.csv"])
    assert set(f_usda["account_code"]).issubset(dims["dim_usda_account.csv"])
    assert set(f_usda["category_id"]).issubset(dims["dim_industry_category.csv"])
    assert set(f_usda["value_type_id"]).issubset(dims["dim_primary_factor.csv"])

    f_bls = pd.read_csv(POWERBI_DIR / "fact_bls_grocery_monthly.csv")
    assert len(f_bls) == 1_001
    assert f_bls.duplicated(subset=["date_key", "series_id"]).sum() == 0
    assert set(f_bls["date_key"]).issubset(dims["dim_date.csv"])
    assert set(f_bls["series_id"]).issubset(dims["dim_bls_series.csv"])


# --- 6. Calculator Functional Check ---
def test_basket_calculator_outputs():
    rec = calculate_basket_receipt(50.0, 2024, "Xf1100")
    assert np.isclose(rec["farm_share_usd"], 9.25, atol=1e-6)
    assert np.isclose(rec["marketing_share_usd"], 40.75, atol=1e-6)
    assert np.isclose(rec["industry_sum_usd"], 50.05, atol=0.05)

    custom = calculate_custom_aisle_basket({"Xf1110": 20.0, "Xf1128": 30.0}, year=2024)
    assert np.isclose(custom["total_spend_usd"], 50.0, atol=1e-6)
    assert np.isclose(custom["total_farm_usd"] + custom["total_marketing_usd"], 50.0, atol=0.05)
    assert custom["weighted_farm_cents"] > 20.0  # Eggs (69.1c) pull up Soft drinks (1.3c)
    assert (PROCESSED_DIR / "sample_50_basket_receipt_output.csv").exists()


# --- 7. Unrounded Million-USD Accounting Audit (2024 Xf1100 Food-at-Home) ---
def test_unrounded_million_usd_reconciliation():
    df = pd.read_csv(PROCESSED_DIR / "usda_food_dollar_clean.csv")
    f24_m = df[
        (df["year"] == 2024)
        & (df["account_code"] == "Xf1100")
        & (df["unit"] == "Million U.S. dollars")
    ]
    dom_m = float(
        f24_m[(f24_m["concept"] == "Total spending") & (f24_m["category_id"] == 16)]["value"].iloc[0]
    )
    assert np.isclose(dom_m, 901_038.3, atol=1e-6)

    # Marketing bill: Farm value + Marketing value == exact Domestic food dollars (0.0M gap)
    mb = f24_m[f24_m["concept"] == "Marketing bill"].set_index("category_id")["value"]
    assert np.isclose(float(mb[17]) + float(mb[18]), dom_m, atol=1e-6)
    assert np.isclose(float(mb[17]), 166_703.7, atol=1e-6)
    assert np.isclose(float(mb[18]), 734_334.6, atol=1e-6)

    # Food retail (Category 9): Total == exact sum of its 4 primary factor rows (0.0M gap)
    retail_total = float(
        f24_m[(f24_m["concept"] == "Industry group bill") & (f24_m["category_id"] == 9)]["value"].iloc[0]
    )
    retail_pf_sum = float(
        f24_m[(f24_m["concept"] == "Industry group by primary factor") & (f24_m["category_id"] == 9)]["value"].sum()
    )
    assert np.isclose(retail_total, 260_946.5, atol=1e-6)
    assert np.isclose(retail_pf_sum, retail_total, atol=1e-6)

    # System-wide Salary & benefits and Output taxes: top-level == exact sum across all 13 stages (0.0M gap)
    pf_top = f24_m[f24_m["concept"] == "Primary factor bill"].set_index("value_type_desc")["value"]
    pf_13 = f24_m[f24_m["concept"] == "Industry group by primary factor"].groupby("value_type_desc")["value"].sum()
    assert np.isclose(float(pf_top["Salary and benefits"]), 425_061.8, atol=1e-6)
    assert np.isclose(float(pf_13["Salary and benefits"]), float(pf_top["Salary and benefits"]), atol=1e-6)
    assert np.isclose(float(pf_top["Output taxes"]), 68_980.5, atol=1e-6)
    assert np.isclose(float(pf_13["Output taxes"]), float(pf_top["Output taxes"]), atol=1e-6)
