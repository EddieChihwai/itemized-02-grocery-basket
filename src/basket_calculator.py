"""
Customizable Farm-to-Checkout Grocery Basket Receipt Calculator
Itemized #02: The $50 Grocery Basket (Farm to Checkout)
Author: Eddie Chihwai — Data Analyst (eddiechihwai.substack.com)

Usage (CLI):
    uv run --with pandas python src/basket_calculator.py --amount 50 --year 2024 --account Xf1100 --export-csv

Also importable as a Python module for notebooks, dashboards, or Gumroad buyers:
    from src.basket_calculator import calculate_basket_receipt, calculate_custom_aisle_basket
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent


def _resolve_data_dir() -> Path:
    """Locate processed CSVs in either the repo layout or an unzipped Gumroad pack."""
    repo_dir = ROOT_DIR / "data" / "processed"
    if (repo_dir / "usda_food_dollar_clean.csv").exists():
        return repo_dir
    vault_dir = ROOT_DIR / "datasets"
    if (vault_dir / "usda_food_dollar_clean.csv").exists():
        return vault_dir
    return repo_dir


PROCESSED_DIR = _resolve_data_dir()
USDA_CLEAN_PATH = PROCESSED_DIR / "usda_food_dollar_clean.csv"
BLS_MONTHLY_PATH = PROCESSED_DIR / "bls_monthly_grocery_wages_2015_2026.csv"


def _load_usda_clean() -> pd.DataFrame:
    return pd.read_csv(USDA_CLEAN_PATH)


def _load_latest_hourly_wage() -> tuple[str, float]:
    """Return the latest month label and Avg Private Hourly Earnings (CEU0500000003)."""
    bls = pd.read_csv(BLS_MONTHLY_PATH)
    wages = bls[(bls["series_id"] == "CEU0500000003") & bls["raw_value"].notna()].sort_values("date")
    last = wages.iloc[-1]
    return str(last["date"])[:7], float(last["raw_value"])


def calculate_basket_receipt(
    amount_usd: float = 50.0,
    year: int = 2024,
    account_code: str = "Xf1100",
    df_usda: pd.DataFrame | None = None,
) -> dict:
    """
    Break down any grocery bill (e.g., $50.00) from Farm to Checkout
    using verified USDA ERS Food Dollar cents-per-dollar shares.
    """
    if amount_usd <= 0:
        raise ValueError("amount_usd must be positive.")

    df = _load_usda_clean() if df_usda is None else df_usda
    sub = df[
        (df["year"] == year)
        & (df["account_code"] == account_code)
        & (df["unit"] == "Cents per domestic food dollar")
    ].copy()
    if sub.empty:
        raise ValueError(f"No USDA data found for year={year}, account_code={account_code!r}.")

    account_name = str(sub["account_name"].iloc[0])

    # Marketing Bill (Gross Farm Share vs. Post-Farm Marketing Share)
    mb = sub[sub["concept"] == "Marketing bill"].set_index("category_name")["value"]
    farm_cents = float(mb["Farm share"])
    mktg_cents = float(mb["Marketing share"])

    # Industry Group Bill (13 value-added stages)
    ig = (
        sub[(sub["concept"] == "Industry group bill") & (sub["category_id"] != 1)][
            ["category_id", "category_name", "value"]
        ]
        .rename(columns={"category_name": "industry_group", "value": "cents_per_dollar"})
        .sort_values("cents_per_dollar", ascending=False)
        .reset_index(drop=True)
    )
    ig["share_usd"] = (ig["cents_per_dollar"] / 100.0 * amount_usd).round(2)

    # Primary Factor Bill (Workers vs. Property Income vs. Taxes vs. Imports)
    pf = (
        sub[sub["concept"] == "Primary factor bill"][["value_type_desc", "value"]]
        .rename(columns={"value_type_desc": "primary_factor", "value": "cents_per_dollar"})
        .sort_values("cents_per_dollar", ascending=False)
        .reset_index(drop=True)
    )
    pf["share_usd"] = (pf["cents_per_dollar"] / 100.0 * amount_usd).round(2)

    wage_month, hourly_wage = _load_latest_hourly_wage()
    work_minutes_total = round((amount_usd / hourly_wage) * 60.0, 1)

    return {
        "amount_usd": round(amount_usd, 2),
        "year": year,
        "account_code": account_code,
        "account_name": account_name,
        "farm_share_cents": farm_cents,
        "marketing_share_cents": mktg_cents,
        "farm_share_usd": round(farm_cents / 100.0 * amount_usd, 2),
        "marketing_share_usd": round(mktg_cents / 100.0 * amount_usd, 2),
        "industry_breakdown": ig,
        "primary_factor_breakdown": pf,
        "industry_sum_cents": round(float(ig["cents_per_dollar"].sum()), 1),
        "industry_sum_usd": round(float(ig["share_usd"].sum()), 2),
        "latest_wage_month": wage_month,
        "latest_hourly_wage_usd": hourly_wage,
        "total_work_minutes": work_minutes_total,
    }


def calculate_custom_aisle_basket(
    aisle_spend: dict[str, float],
    year: int = 2024,
    df_usda: pd.DataFrame | None = None,
) -> dict:
    """
    Calculate a weighted Farm-to-Checkout receipt for a custom trolley
    split across specific USDA supermarket aisles (e.g., Xf1110 Eggs, Xf1103 Beef).
    """
    if not aisle_spend or any(v < 0 for v in aisle_spend.values()):
        raise ValueError("aisle_spend must be non-empty with non-negative dollar amounts.")
    total_spend = sum(aisle_spend.values())
    if total_spend <= 0:
        raise ValueError("Total spend across aisles must be greater than $0.")

    df = _load_usda_clean() if df_usda is None else df_usda
    line_rows = []
    for code, spend in aisle_spend.items():
        if spend == 0:
            continue
        rec = calculate_basket_receipt(amount_usd=spend, year=year, account_code=code, df_usda=df)
        line_rows.append(
            {
                "account_code": code,
                "aisle_name": rec["account_name"],
                "spend_usd": round(spend, 2),
                "weight_pct": round(spend / total_spend * 100.0, 2),
                "farm_share_cents": rec["farm_share_cents"],
                "farm_usd": round(rec["farm_share_cents"] / 100.0 * spend, 2),
                "marketing_usd": round(rec["marketing_share_cents"] / 100.0 * spend, 2),
            }
        )

    lines_df = pd.DataFrame(line_rows)
    total_farm_usd = round(float(lines_df["farm_usd"].sum()), 2)
    total_mktg_usd = round(float(lines_df["marketing_usd"].sum()), 2)
    weighted_farm_cents = round((total_farm_usd / total_spend) * 100.0, 2)

    return {
        "year": year,
        "total_spend_usd": round(total_spend, 2),
        "total_farm_usd": total_farm_usd,
        "total_marketing_usd": total_mktg_usd,
        "weighted_farm_cents": weighted_farm_cents,
        "weighted_marketing_cents": round(100.0 - weighted_farm_cents, 2),
        "line_items": lines_df,
    }


def format_receipt(receipt: dict) -> str:
    """Format a single basket receipt in plain, readable receipt style."""
    lines = [
        "=" * 62,
        f"  ITEMIZED RECEIPT — {receipt['account_name'].upper()} ({receipt['year']})",
        f"  Checkout Total: ${receipt['amount_usd']:.2f}  (~{receipt['total_work_minutes']:.1f} mins of avg work @ ${receipt['latest_hourly_wage_usd']:.2f}/hr)",
        "-" * 62,
        f"  Farmer's Gross Share ({receipt['farm_share_cents']:5.1f}¢/$1):   ${receipt['farm_share_usd']:>7.2f}",
        f"  Post-Farm Chain      ({receipt['marketing_share_cents']:5.1f}¢/$1):   ${receipt['marketing_share_usd']:>7.2f}",
        "-" * 62,
        "  BY SUPPLY-CHAIN STAGE (Industry Group Value Added):",
    ]
    for _, row in receipt["industry_breakdown"].iterrows():
        lines.append(f"    {row['industry_group'][:38]:<38s} {row['cents_per_dollar']:5.1f}¢  ${row['share_usd']:6.2f}")
    lines.append(f"    {'SUM (USDA 1-dec rounding)':<38s} {receipt['industry_sum_cents']:5.1f}¢  ${receipt['industry_sum_usd']:6.2f}")
    lines.append("-" * 62)
    lines.append("  WHO GETS PAID ACROSS THE WHOLE CHAIN (Primary Factors):")
    for _, row in receipt["primary_factor_breakdown"].iterrows():
        lines.append(f"    {row['primary_factor'][:38]:<38s} {row['cents_per_dollar']:5.1f}¢  ${row['share_usd']:6.2f}")
    lines.append("=" * 62)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Itemized #02: Farm-to-Checkout Grocery Basket Calculator")
    parser.add_argument("--amount", type=float, default=50.0, help="Checkout basket amount in USD (default: 50.0)")
    parser.add_argument("--year", type=int, default=2024, help="USDA Food Dollar year 2007-2024 (default: 2024)")
    parser.add_argument("--account", type=str, default="Xf1100", help="USDA account code (default: Xf1100 Food at home)")
    parser.add_argument("--export-csv", action="store_true", help="Export sample $50 receipt breakdown CSV")
    args = parser.parse_args()

    df_usda = _load_usda_clean()
    receipt = calculate_basket_receipt(args.amount, args.year, args.account, df_usda=df_usda)
    print(format_receipt(receipt))

    # Example contrast: $50 Whole-Staples Trolley vs. $50 Packaged/Processed Trolley
    whole_trolley = {"Xf1110": 10.0, "Xf1103": 15.0, "Xf1108": 10.0, "Xf1113": 7.5, "Xf1114": 7.5}
    packaged_trolley = {"Xf1102": 10.0, "Xf1117": 10.0, "Xf1128": 10.0, "Xf1101": 10.0, "Xf1118": 10.0}
    w_res = calculate_custom_aisle_basket(whole_trolley, year=args.year, df_usda=df_usda)
    p_res = calculate_custom_aisle_basket(packaged_trolley, year=args.year, df_usda=df_usda)

    print("\nTWO $50 TROLLEYS, TWO COMPLETELY DIFFERENT FARM PAYOUTS:")
    print(f"  Whole-Staples Trolley ($50):    Farmer gets ${w_res['total_farm_usd']:.2f} ({w_res['weighted_farm_cents']:.1f}¢/$1)")
    print(f"  Packaged/Processed Trolley ($50): Farmer gets ${p_res['total_farm_usd']:.2f} ({p_res['weighted_farm_cents']:.1f}¢/$1)")

    if args.export_csv:
        out_path = PROCESSED_DIR / "sample_50_basket_receipt_output.csv"
        ig = receipt["industry_breakdown"].copy()
        ig["basket_amount_usd"] = receipt["amount_usd"]
        ig["year"] = receipt["year"]
        ig["account_code"] = receipt["account_code"]
        ig["account_name"] = receipt["account_name"]
        ig.to_csv(out_path, index=False)
        print(f"\nExported sample receipt -> {out_path}")


if __name__ == "__main__":
    main()
