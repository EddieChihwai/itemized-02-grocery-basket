# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "pandas",
#     "numpy",
#     "matplotlib",
# ]
# ///
"""
Stage 4 (pace-execute): Render 4 publication-grade Itemized #02 charts,
a 4-slide vector LinkedIn PDF carousel, and package the Gumroad downloadable zip vault.

Author: Eddie Chihwai — Data Analyst (eddiechihwai.substack.com | chihwai.gumroad.com)
Run:
    uv run --with pandas --with numpy --with matplotlib python src/build_stage4_assets.py
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd

plt.rcParams["text.parse_math"] = False
plt.rcParams["font.family"] = "DejaVu Sans"

# Ensure repo root is importable for src.basket_calculator
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.basket_calculator import calculate_custom_aisle_basket

# --- Exact Itemized Brand Palette (Matching Issue #01) ---
BG_CREAM = "#FAF6F0"
PANEL_WHITE = "#FFFFFF"
ESPRESSO_DARK = "#2C1A12"
TERRACOTTA = "#D84315"
CAFE_ORANGE = "#EF6C00"
WAGE_GREEN = "#2E7D32"
MILK_BLUE = "#0277BD"
SLATE_GRAY = "#607D8B"
TAUPE = "#8D6E63"
LIGHT_TAUPE = "#A1887F"
BAR_NEUTRAL = "#C7B8AE"
GRID_TAN = "#E6DDD2"
SPINE_TAN = "#BCAAA4"
MUTED_BROWN = "#5D4037"

WATERMARK_TEXT = "Chart: Eddie Chihwai  •  Itemized"


def style_axes(ax: plt.Axes, grid_axis: str = "both") -> None:
    ax.set_facecolor(PANEL_WHITE)
    ax.grid(True, axis=grid_axis, color=GRID_TAN, linewidth=0.8, alpha=0.85, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(SPINE_TAN)
    ax.spines["bottom"].set_color(SPINE_TAN)
    ax.tick_params(colors=ESPRESSO_DARK, labelsize=8.8)


def add_frame_text(fig: plt.Figure, title: str, footer_left: str) -> None:
    fig.suptitle(
        title,
        fontsize=12.0,
        fontweight="bold",
        color=ESPRESSO_DARK,
        y=0.965,
    )
    fig.text(
        0.02,
        0.014,
        footer_left,
        ha="left",
        va="bottom",
        fontsize=8.0,
        color=MUTED_BROWN,
    )
    fig.text(
        0.98,
        0.014,
        WATERMARK_TEXT,
        ha="right",
        va="bottom",
        fontsize=8.8,
        fontweight="bold",
        color=ESPRESSO_DARK,
    )


def build_chart1(receipt_2024: pd.DataFrame, trends: pd.DataFrame) -> plt.Figure:
    """Chart 1: The $50 Grocery Basket Receipt (2024 Food-at-Home)."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.0, 6.3), dpi=180, gridspec_kw={"width_ratios": [1.35, 1.0]}
    )
    fig.patch.set_facecolor(BG_CREAM)
    style_axes(ax1, grid_axis="x")
    style_axes(ax2, grid_axis="x")

    # Panel A: 13 supply-chain industry groups (sorted largest at top)
    r_plot = receipt_2024.sort_values("usd_per_50_basket", ascending=True).reset_index(drop=True)
    short_labels = {
        9: "Supermarkets & Grocery Stores",
        6: "Food Factories & Packaging",
        8: "Wholesale Distributors",
        7: "Trucking, Rail & Cold Storage",
        4: "Livestock Farming",
        2: "Farm Supplies (Seed, Feed, Fert.)",
        12: "Banks, Loans & Insurance",
        3: "Crop Farming",
        11: "Electricity, Fuel & Gas",
        14: "Marketing & Advertising",
        13: "Legal & Accounting",
        5: "Forestry, Fishing & Ag Services",
        10: "Ancillary Food Services",
    }
    labels = [short_labels[int(cid)] for cid in r_plot["category_id"]]

    def stage_color(row: pd.Series) -> str:
        cid = int(row["category_id"])
        if cid == 9:
            return TERRACOTTA
        if cid == 6:
            return CAFE_ORANGE
        if cid in (2, 3, 4, 5):
            return WAGE_GREEN
        return TAUPE

    colors = [stage_color(row) for _, row in r_plot.iterrows()]
    y = np.arange(len(r_plot))
    ax1.barh(y, r_plot["usd_per_50_basket"], color=colors, height=0.72, edgecolor=ESPRESSO_DARK, linewidth=0.45, zorder=3)
    for i, row in r_plot.iterrows():
        val = float(row["usd_per_50_basket"])
        cents = float(row["cents_per_dollar"])
        ax1.text(
            val + 0.22,
            i,
            f"${val:.2f} ({cents:.1f}%)",
            va="center",
            ha="left",
            fontsize=8.0,
            fontweight="bold" if cents >= 10 else "normal",
            color=ESPRESSO_DARK,
        )
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8.4)
    ax1.set_xlim(0, 19.2)
    ax1.set_xlabel("Share of a $50 Grocery Bill (USD)", fontsize=9.6, color=ESPRESSO_DARK)
    ax1.set_title("A. Value Added at Each Supply-Chain Stage (2024, per $50)", fontsize=11.0, fontweight="bold", color=ESPRESSO_DARK, pad=10)

    # Compact legend inside Panel A (middle-right open space)
    leg_patches = [
        mpatches.Patch(color=TERRACOTTA, label="Supermarket Retail"),
        mpatches.Patch(color=CAFE_ORANGE, label="Food Factories & Packaging"),
        mpatches.Patch(color=WAGE_GREEN, label="Farm & Ag Inputs"),
        mpatches.Patch(color=TAUPE, label="Logistics & Overhead"),
    ]
    ax1.legend(handles=leg_patches, loc="center right", bbox_to_anchor=(0.985, 0.56), fontsize=7.9, frameon=True, facecolor=PANEL_WHITE, edgecolor=GRID_TAN)

    # Callout box bridging Gross Farm Share ($9.25) vs Direct Farm Value-Added ($5.10)
    farm_bridge_text = (
        "Gross Farm-Gate Share = $9.25 (18.5¢/$1) — NOT farmer profit\n"
        "• $5.10 direct farm value-added (livestock, crops, ag)\n"
        "• $4.15 intermediate inputs (seed, feed, fuel, loans)\n"
        "Post-Farm Supply Chain = $40.75 (81.5¢/$1)"
    )
    ax1.text(
        0.985,
        0.05,
        farm_bridge_text,
        transform=ax1.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.6,
        color=ESPRESSO_DARK,
        linespacing=1.42,
        bbox={"boxstyle": "round,pad=0.55", "facecolor": "#F1F8E9", "edgecolor": WAGE_GREEN, "linewidth": 1.1},
    )

    # Panel B: Who Actually Gets Paid Across the Whole $50 (4 Primary Factors)
    fah24 = trends[(trends["year"] == 2024) & (trends["channel"] == "Food-at-home")].iloc[0]
    factors = [
        ("Output Taxes\n(Net of Subsidies)", float(fah24["output_taxes_cents"]), SLATE_GRAY),
        ("Imported Inputs\n& Ingredients", float(fah24["imported_inputs_cents"]), CAFE_ORANGE),
        ("Profit, Rent, Interest\n& Depreciation*", float(fah24["property_income_cents"]), TERRACOTTA),
        ("Workers' Pay\n& Benefits", float(fah24["salary_benefits_cents"]), MILK_BLUE),
    ]
    f_labels = [f[0] for f in factors]
    f_usd = [f[1] * 0.50 for f in factors]
    f_cents = [f[1] for f in factors]
    f_colors = [f[2] for f in factors]

    yf = np.arange(len(factors))
    ax2.barh(yf, f_usd, color=f_colors, height=0.56, edgecolor=ESPRESSO_DARK, linewidth=0.55, zorder=3)
    for i, (u, c) in enumerate(zip(f_usd, f_cents)):
        ax2.text(
            u + 0.45,
            i,
            f"${u:.2f}\n({c:.1f}%)",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
            color=ESPRESSO_DARK,
        )
    ax2.set_yticks(yf)
    ax2.set_yticklabels(f_labels, fontsize=8.8, fontweight="bold")
    ax2.set_ylim(-1.35, 3.65)
    ax2.set_xlim(0, 30.8)
    ax2.set_xlabel("Share of a $50 Grocery Bill (USD)", fontsize=9.6, color=ESPRESSO_DARK)
    ax2.set_title("B. Who Actually Gets Paid Across the Whole $50", fontsize=11.0, fontweight="bold", color=ESPRESSO_DARK, pad=10)

    # Inside the Supermarket's $14.50 cut (category_id == 9)
    retail_row = receipt_2024[receipt_2024["category_id"] == 9].iloc[0]
    retail_box = (
        f"Inside the Supermarket's ${retail_row['usd_per_50_basket']:.2f} Allocation (29.0¢/$1):\n"
        f"• ${retail_row['salary_benefits_usd_50']:.2f} store workers' pay & benefits (~55%)\n"
        f"• ${retail_row['property_income_usd_50']:.2f} property income: rent, gear, interest & profit (~27%)\n"
        f"• ${retail_row['output_taxes_usd_50']:.2f} output taxes + ${retail_row['imported_inputs_usd_50']:.2f} imports (~18%)\n"
        "*4 rounded 1-dec components sum to $14.45 (unrounded: $14.48)."
    )
    ax2.text(
        0.50,
        0.045,
        retail_box,
        transform=ax2.transAxes,
        ha="center",
        va="bottom",
        fontsize=7.6,
        color=ESPRESSO_DARK,
        linespacing=1.42,
        bbox={"boxstyle": "round,pad=0.55", "facecolor": "#FFF3E0", "edgecolor": TERRACOTTA, "linewidth": 1.1},
    )

    add_frame_text(
        fig,
        "Inside a Modeled $50 U.S. Supermarket Bill: $9.25 Is Farm-Gate Share—While $23.60 Pays Workers",
        "Source: USDA ERS Food Dollar Series (March 2026 release; 2024 U.S. Food-at-Home). Published 1-dec stages sum to $50.05 (unrounded $901.0B sums to $50.00).",
    )
    plt.tight_layout(rect=[0, 0.038, 1, 0.925])
    return fig


def build_chart2(trends: pd.DataFrame, aisles: pd.DataFrame) -> plt.Figure:
    """Chart 2: Did Farmers Profit From Grocery Inflation? (2007-2024 + 10 Flagship Aisles)."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.0, 6.3), dpi=180, gridspec_kw={"width_ratios": [1.22, 1.12]}
    )
    fig.patch.set_facecolor(BG_CREAM)
    style_axes(ax1, grid_axis="both")
    style_axes(ax2, grid_axis="x")

    # Panel A: 18-year farm share trajectory across 3 channels
    fah = trends[trends["channel"] == "Food-at-home"].sort_values("year")
    all_food = trends[trends["channel"] == "All"].sort_values("year")
    fafh = trends[trends["channel"] == "Food-away-from-home"].sort_values("year")

    ax1.axvspan(2021, 2024, color="#FFB300", alpha=0.14, label="2021–2024 Grocery Inflation Wave")
    ax1.plot(fah["year"], fah["farm_share_cents"], color=WAGE_GREEN, lw=2.8, marker="o", markersize=4.8, label="Supermarket Groceries (Food-at-Home)")
    ax1.plot(all_food["year"], all_food["farm_share_cents"], color=ESPRESSO_DARK, lw=2.0, ls="--", label="All Food Combined (Mixes Restaurants)")
    ax1.plot(fafh["year"], fafh["farm_share_cents"], color=TERRACOTTA, lw=2.0, ls=":", marker="s", markersize=3.2, label="Restaurants & Takeout (Away-from-Home)")

    # Key annotations on Food-at-home line
    p14 = float(fah.loc[fah["year"] == 2014, "farm_share_cents"].iloc[0])
    p20 = float(fah.loc[fah["year"] == 2020, "farm_share_cents"].iloc[0])
    p22 = float(fah.loc[fah["year"] == 2022, "farm_share_cents"].iloc[0])
    p24 = float(fah.loc[fah["year"] == 2024, "farm_share_cents"].iloc[0])
    p07 = float(fah.loc[fah["year"] == 2007, "farm_share_cents"].iloc[0])

    ax1.annotate(f"2007:\n{p07:.1f}¢", xy=(2007, p07), xytext=(2007.0, 22.8), ha="center",
                 arrowprops={"arrowstyle": "->", "color": WAGE_GREEN, "lw": 1.1}, fontsize=8.0, fontweight="bold", color=WAGE_GREEN)
    ax1.annotate(f"2014 Peak: {p14:.1f}¢\n($11.25 per $50)", xy=(2014, p14), xytext=(2014.0, 24.4), ha="center",
                 arrowprops={"arrowstyle": "->", "color": WAGE_GREEN, "lw": 1.3}, fontsize=8.2, fontweight="bold", color=WAGE_GREEN)
    ax1.annotate(f"2020 Low: {p20:.1f}¢", xy=(2020, p20), xytext=(2018.8, 14.3), ha="center",
                 arrowprops={"arrowstyle": "->", "color": ESPRESSO_DARK, "lw": 1.1}, fontsize=8.0, fontweight="bold", color=ESPRESSO_DARK)
    ax1.annotate(f"2022: {p22:.1f}¢", xy=(2022, p22), xytext=(2021.7, 22.1), ha="center",
                 arrowprops={"arrowstyle": "->", "color": WAGE_GREEN, "lw": 1.1}, fontsize=7.9, fontweight="bold", color=WAGE_GREEN)
    ax1.annotate(f"2024: {p24:.1f}¢\n($9.25/$50)", xy=(2024, p24), xytext=(2023.4, 15.0), ha="center",
                 arrowprops={"arrowstyle": "->", "color": TERRACOTTA, "lw": 1.3}, fontsize=8.0, fontweight="bold", color=TERRACOTTA)

    # Note explaining why "All Food" is lower (11.8c)
    ax1.annotate("Why '~12¢' headlines mislead:\nAll Food mixes in restaurants (7.1¢)",
                 xy=(2024, 11.8), xytext=(2015.4, 4.75),
                 arrowprops={"arrowstyle": "->", "color": ESPRESSO_DARK, "lw": 1.0},
                 fontsize=7.4, color=ESPRESSO_DARK, zorder=6,
                 bbox={"boxstyle": "round,pad=0.35", "facecolor": BG_CREAM, "edgecolor": SPINE_TAN, "lw": 0.9})

    ax1.set_xticks(list(range(2007, 2024, 2)) + [2024])
    ax1.set_xlim(2006.3, 2024.8)
    ax1.set_ylim(4.0, 27.0)
    ax1.set_xlabel("Calendar Year", fontsize=9.6, color=ESPRESSO_DARK)
    ax1.set_ylabel("Farmer's Gross Share (Cents per $1 Spent)", fontsize=9.6, color=ESPRESSO_DARK)
    ax1.set_title("A. Farmer's Cents per $1 Spent on Food (2007–2024)", fontsize=11.0, fontweight="bold", color=ESPRESSO_DARK, pad=10)
    ax1.legend(loc="lower left", bbox_to_anchor=(0.01, 0.02), fontsize=7.7, frameon=True, facecolor=PANEL_WHITE, edgecolor=GRID_TAN)

    # Panel B: 10 flagship supermarket aisles across processing tiers
    flagship_codes = ["Xf1110", "Xf1103", "Xf1108", "Xf1113", "Xf1106", "Xf1114", "Xf1101", "Xf1117", "Xf1102", "Xf1128"]
    sub = aisles[aisles["account_code"].isin(flagship_codes)].copy()
    sub = sub.sort_values("farm_usd_per_50", ascending=True).reset_index(drop=True)
    clean_aisle_names = {
        "Xf1110": "Fresh Eggs",
        "Xf1103": "Beef",
        "Xf1108": "Fresh Milk",
        "Xf1113": "Fresh Fruits",
        "Xf1106": "Poultry",
        "Xf1114": "Fresh Vegetables",
        "Xf1101": "Cereals",
        "Xf1117": "Snack Foods",
        "Xf1102": "Bakery Products",
        "Xf1128": "Soft Drinks & Water",
    }
    a_labels = [clean_aisle_names[c] for c in sub["account_code"]]
    a_colors = [WAGE_GREEN if t == "Minimally Processed Staples" else TERRACOTTA for t in sub["processing_tier"]]

    ya = np.arange(len(sub))
    ax2.barh(ya, sub["farm_usd_per_50"], color=a_colors, height=0.66, edgecolor=ESPRESSO_DARK, linewidth=0.45, zorder=3)
    ax2.axvline(9.25, color=ESPRESSO_DARK, ls="--", lw=1.4, zorder=2)
    ax2.text(9.85, 0.05, "All Groceries\nAvg: $9.25", va="bottom", ha="left", fontsize=7.8, fontweight="bold", color=ESPRESSO_DARK, zorder=5,
             bbox={"boxstyle": "round,pad=0.25", "facecolor": BG_CREAM, "edgecolor": SPINE_TAN, "lw": 0.7})

    for i, row in sub.iterrows():
        u = float(row["farm_usd_per_50"])
        c = float(row["farm_share_cents"])
        ax2.text(
            u + 0.55,
            i,
            f"${u:.2f} ({c:.1f}¢)",
            va="center",
            ha="left",
            fontsize=8.3,
            fontweight="bold",
            color=ESPRESSO_DARK,
            zorder=5,
            bbox={"boxstyle": "square,pad=0.14", "facecolor": PANEL_WHITE, "edgecolor": "none", "alpha": 0.94},
        )

    # 3-tier medians calculated dynamically across all 27 retail aisles
    t_med = aisles.groupby("processing_tier")["farm_share_cents"].median()
    tier_leg = [
        mpatches.Patch(color=WAGE_GREEN, label=f"Minimally Processed (median {t_med['Minimally Processed Staples']:.1f}¢/$1)"),
        mpatches.Patch(color=CAFE_ORANGE, label=f"Moderately Processed (median {t_med['Moderately Processed']:.1f}¢/$1)*"),
        mpatches.Patch(color=TERRACOTTA, label=f"Highly Processed (median {t_med['Highly Processed & Packaged']:.1f}¢/$1)"),
    ]
    ax2.legend(handles=tier_leg, loc="lower right", fontsize=7.5, title="All 27 Retail Aisles — Tier Medians", title_fontsize=7.7,
               frameon=True, facecolor=PANEL_WHITE, edgecolor=GRID_TAN)

    ax2.set_yticks(ya)
    ax2.set_yticklabels(a_labels, fontsize=8.9, fontweight="bold")
    ax2.set_xlim(0, 44.5)
    ax2.set_xlabel("Farmer's Gross Share of $50 Spent in That Aisle (USD)", fontsize=9.6, color=ESPRESSO_DARK)
    ax2.set_title("B. Farmer's Cut Varies Wildly by Supermarket Aisle (2024)", fontsize=11.0, fontweight="bold", color=ESPRESSO_DARK, pad=10)

    add_frame_text(
        fig,
        "What Happened to the Farmer's Share of the U.S. Grocery Dollar? (22.5¢ in 2014 → 18.5¢ in 2024)",
        "Source: USDA ERS Food Dollar Series (2007–2024 U.S. Food-at-Home; excl. Xf1126). Note: Nominal U.S. farm-gate grocery value still rose from $145.0B (2014) to $166.7B (2024).",
    )
    plt.tight_layout(rect=[0, 0.038, 1, 0.925])
    return fig


def build_chart3(comp: pd.DataFrame, bls_monthly: pd.DataFrame) -> plt.Figure:
    """Chart 3: Everyday Staples in Minutes of Work (2015 Full Year vs. 2026 YTD Jan-Nov)."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.0, 6.3), dpi=180, gridspec_kw={"width_ratios": [1.15, 1.15]}
    )
    fig.patch.set_facecolor(BG_CREAM)
    style_axes(ax1, grid_axis="x")
    style_axes(ax2, grid_axis="both")

    # Panel A: Grouped horizontal bar chart (sorted largest 2026 YTD work-minutes at top)
    c_plot = comp.sort_values("work_mins_2026_ytd_us", ascending=True).reset_index(drop=True)

    y_labels = []
    for _, row in c_plot.iterrows():
        sid = row["series_id"]
        if sid == "APU0000703112":
            y_labels.append(f"100% Ground Beef\n1 lb (${row['price_2026_ytd_us']:.2f}) | ${row['price_2026_ytd_metric']:.2f}/kg")
        elif sid == "APU0000709112":
            y_labels.append(f"Fresh Whole Milk\n1 gal (${row['price_2026_ytd_us']:.2f}) | ${row['price_2026_ytd_metric']:.2f}/L")
        elif sid == "APU0000FF1101":
            y_labels.append(f"Boneless Chicken Breast\n1 lb (${row['price_2026_ytd_us']:.2f}) | ${row['price_2026_ytd_metric']:.2f}/kg")
        elif sid == "APU0000708111":
            y_labels.append(f"Grade A Large Eggs\n1 dozen (${row['price_2026_ytd_us']:.2f}; peak ${row['peak_price_us_2015_2026']:.2f} in '25)")
        else:
            y_labels.append(f"White Pan Bread\n1 lb (${row['price_2026_ytd_us']:.2f}) | ${row['price_2026_ytd_metric']:.2f}/kg")

    y = np.arange(len(c_plot))
    h = 0.35
    ax1.barh(y - h / 2, c_plot["work_mins_2015_us"], height=h, color=LIGHT_TAUPE, edgecolor=ESPRESSO_DARK, linewidth=0.4, label="2015 Full-Year Avg ($25.01/hr)", zorder=3)
    colors_26 = [TERRACOTTA if pct > 0 else WAGE_GREEN for pct in c_plot["work_mins_change_pct"]]
    ax1.barh(y + h / 2, c_plot["work_mins_2026_ytd_us"], height=h, color=colors_26, edgecolor=ESPRESSO_DARK, linewidth=0.4, zorder=3)

    for i, row in c_plot.iterrows():
        m15 = float(row["work_mins_2015_us"])
        m26 = float(row["work_mins_2026_ytd_us"])
        pct = float(row["work_mins_change_pct"])
        ax1.text(m15 + 0.18, i - h / 2, f"{m15:.1f}m", va="center", ha="left", fontsize=7.9, color=MUTED_BROWN)
        col_txt = TERRACOTTA if pct > 0 else WAGE_GREEN
        ax1.text(m26 + 0.18, i + h / 2, f"{m26:.1f}m ({pct:+.1f}%)", va="center", ha="left", fontsize=8.1, fontweight="bold", color=col_txt)

    ax1.set_yticks(y)
    ax1.set_yticklabels(y_labels, fontsize=8.3, fontweight="bold")
    ax1.set_xlim(0, 15.2)
    ax1.set_xlabel("Minutes of Work at Average U.S. Private Wage", fontsize=9.6, color=ESPRESSO_DARK)
    ax1.set_title("A. Minutes of Average Work per Staple (2015 Avg vs. 2026 YTD)", fontsize=10.8, fontweight="bold", color=ESPRESSO_DARK, pad=10)

    leg_a = [
        mpatches.Patch(color=LIGHT_TAUPE, label="2015 Full-Year Avg ($25.01/hr)"),
        mpatches.Patch(color=WAGE_GREEN, label="2026 YTD — Easier to Afford ($37.62/hr)"),
        mpatches.Patch(color=TERRACOTTA, label="2026 YTD — Harder to Afford (+8.5% work)"),
    ]
    ax1.legend(handles=leg_a, loc="lower right", bbox_to_anchor=(0.99, 0.21), fontsize=7.5, frameon=True, facecolor=PANEL_WHITE, edgecolor=GRID_TAN)

    b15_p = float(comp["price_2015_us"].sum())
    b26_p = float(comp["price_2026_ytd_us"].sum())
    b15_m = float(comp["work_mins_2015_us"].sum())
    b26_m = float(comp["work_mins_2026_ytd_us"].sum())
    basket_box = (
        f"5-Staple Mini-Basket: ${b15_p:.2f} → ${b26_p:.2f} (+{(b26_p/b15_p-1)*100:.1f}%)\n"
        f"Work-Time: {b15_m:.1f} mins → {b26_m:.1f} mins ({(b26_m/b15_m-1)*100:+.1f}%)"
    )
    ax1.text(
        0.99,
        0.025,
        basket_box,
        transform=ax1.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.7,
        fontweight="bold",
        color=ESPRESSO_DARK,
        linespacing=1.4,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": "#E8F5E9", "edgecolor": WAGE_GREEN, "linewidth": 1.0},
    )

    # Panel B: Monthly Work-Minutes Timeline (Jan 2015 - Nov 2026)
    bm = bls_monthly.copy()
    bm["date_dt"] = pd.to_datetime(bm["date"])

    line_specs = [
        ("APU0000703112", "100% Ground Beef (1 lb)", TERRACOTTA, 2.5, "-"),
        ("APU0000708111", "Eggs, Grade A Large (1 doz)", CAFE_ORANGE, 2.0, "-"),
        ("APU0000FF1101", "Boneless Chicken Breast (1 lb)", MILK_BLUE, 1.85, "-"),
        ("APU0000709112", "Fresh Whole Milk (1 gal)", WAGE_GREEN, 1.85, "--"),
    ]
    for sid, label, col, lw, ls in line_specs:
        s = bm[bm["series_id"] == sid].sort_values("date_dt")
        ax2.plot(s["date_dt"], s["work_minutes_us"], color=col, lw=lw, ls=ls, label=label, zorder=3)

    # Dynamic egg peak annotation (bird-flu surge in 2025)
    egg_s = bm[(bm["series_id"] == "APU0000708111") & bm["work_minutes_us"].notna()]
    egg_peak = egg_s.loc[egg_s["price_us"].idxmax()]
    ep_dt = egg_peak["date_dt"]
    ep_m = float(egg_peak["work_minutes_us"])
    ep_p = float(egg_peak["price_us"])
    ax2.annotate(
        f"Bird-Flu Egg Peak:\n${ep_p:.2f}/doz ({ep_m:.1f}m)\n{ep_dt.strftime('%b %Y')}",
        xy=(ep_dt, ep_m),
        xytext=(pd.Timestamp("2019-10-01"), 11.45),
        ha="center",
        arrowprops={"arrowstyle": "->", "color": CAFE_ORANGE, "lw": 1.3},
        fontsize=7.7,
        fontweight="bold",
        color="#BF360C",
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#FFF8E1", "edgecolor": CAFE_ORANGE, "lw": 0.9},
    )

    # Annotate 2026 Ground Beef climb
    beef_s = bm[(bm["series_id"] == "APU0000703112") & bm["work_minutes_us"].notna()].sort_values("date_dt")
    b_last = beef_s.iloc[-1]
    ax2.annotate(
        f"Beef climbs\n${b_last['price_us']:.2f}/lb ({b_last['work_minutes_us']:.1f}m)",
        xy=(b_last["date_dt"], float(b_last["work_minutes_us"])),
        xytext=(pd.Timestamp("2024-07-01"), 12.15),
        ha="center",
        arrowprops={"arrowstyle": "->", "color": TERRACOTTA, "lw": 1.2},
        fontsize=7.6,
        fontweight="bold",
        color=TERRACOTTA,
    )

    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_ylim(2.2, 13.4)
    ax2.set_xlabel("Year (Monthly Observations; Oct 2025 Survey Blank)", fontsize=9.6, color=ESPRESSO_DARK)
    ax2.set_ylabel("Minutes of Average Hourly Work", fontsize=9.6, color=ESPRESSO_DARK)
    ax2.set_title("B. Monthly Work-Minutes Timeline (Jan 2015 – Nov 2026)", fontsize=10.8, fontweight="bold", color=ESPRESSO_DARK, pad=10)
    ax2.legend(loc="lower left", fontsize=7.6, frameon=True, facecolor=PANEL_WHITE, edgecolor=GRID_TAN)

    add_frame_text(
        fig,
        "At Average U.S. Private Wages (+50%), 4 of 5 Staples Take Less Work-Time Since 2015—Except Beef (+8.5%)",
        "Source: U.S. BLS Public API (Jan 2015–Nov 2026; Oct 2025 CPI survey blank). Avg private wage: $25.01/hr (2015) → $37.62/hr (2026 YTD). 1 kg = 2.205 lb; 1 gal = 3.785 L.",
    )
    plt.tight_layout(rect=[0, 0.038, 1, 0.925])
    return fig


def build_chart4_bonus(df_usda_clean: pd.DataFrame) -> plt.Figure:
    """Chart 4 (Bonus): Whole-Staples vs. Packaged $50 Trolley (6.1x Farm Payout Difference)."""
    whole_trolley = {"Xf1110": 10.0, "Xf1103": 15.0, "Xf1108": 10.0, "Xf1113": 7.5, "Xf1114": 7.5}
    packaged_trolley = {"Xf1102": 10.0, "Xf1117": 10.0, "Xf1128": 10.0, "Xf1101": 10.0, "Xf1118": 10.0}

    w_res = calculate_custom_aisle_basket(whole_trolley, year=2024, df_usda=df_usda_clean)
    p_res = calculate_custom_aisle_basket(packaged_trolley, year=2024, df_usda=df_usda_clean)
    ratio = w_res["total_farm_usd"] / p_res["total_farm_usd"]

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14.0, 6.3), dpi=180, gridspec_kw={"width_ratios": [1.0, 1.32]}
    )
    fig.patch.set_facecolor(BG_CREAM)
    style_axes(ax1, grid_axis="y")
    style_axes(ax2, grid_axis="x")

    # Panel A: 3 vertical stacked bars comparing $50 Trolleys
    cats = ["Whole-Staples\n$50 Trolley", "Typical U.S.\n$50 Trolley", "Packaged Foods\n$50 Trolley"]
    farm_vals = [float(w_res["total_farm_usd"]), 9.25, float(p_res["total_farm_usd"])]
    post_vals = [float(w_res["total_marketing_usd"]), 40.75, float(p_res["total_marketing_usd"])]
    post_colors = [BAR_NEUTRAL, BAR_NEUTRAL, TERRACOTTA]

    x = np.arange(3)
    w = 0.56
    ax1.bar(x, farm_vals, width=w, color=WAGE_GREEN, edgecolor=ESPRESSO_DARK, linewidth=0.55, label="Gross Farm-Gate Share", zorder=3)
    ax1.bar(x, post_vals, width=w, bottom=farm_vals, color=post_colors, edgecolor=ESPRESSO_DARK, linewidth=0.55, label="Post-Farm (Factory, Truck, Store)", zorder=3)

    # Clear centered segment labels
    ax1.text(0, farm_vals[0] / 2, f"${farm_vals[0]:.2f}\nFarm-Gate\n({farm_vals[0]/50*100:.1f}%)", ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")
    ax1.text(0, farm_vals[0] + post_vals[0] / 2, f"${post_vals[0]:.2f}\nPost-Farm\n({post_vals[0]/50*100:.1f}%)", ha="center", va="center", fontsize=8.4, fontweight="bold", color=ESPRESSO_DARK)

    ax1.text(1, farm_vals[1] / 2, f"${farm_vals[1]:.2f}\n({farm_vals[1]/50*100:.1f}%)", ha="center", va="center", fontsize=8.2, fontweight="bold", color="white")
    ax1.text(1, farm_vals[1] + post_vals[1] / 2, f"${post_vals[1]:.2f}\nPost-Farm\n({post_vals[1]/50*100:.1f}%)", ha="center", va="center", fontsize=8.4, fontweight="bold", color=ESPRESSO_DARK)

    ax1.text(2, farm_vals[2] + 0.5, f"${farm_vals[2]:.2f} ({farm_vals[2]/50*100:.1f}%)", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="white")
    ax1.text(2, farm_vals[2] + post_vals[2] / 2 + 1.8, f"${post_vals[2]:.2f}\nPost-Farm\n({post_vals[2]/50*100:.1f}%)", ha="center", va="center", fontsize=8.5, fontweight="bold", color="white")

    # 6.1x badge cleanly positioned below the top legend bar
    ax1.annotate(
        f"{ratio:.1f}× Larger Farm-Gate Share!",
        xy=(0, 50.6),
        xytext=(1.0, 55.6),
        ha="center",
        va="center",
        fontsize=8.9,
        fontweight="bold",
        color=WAGE_GREEN,
        bbox={"boxstyle": "round,pad=0.38", "facecolor": "#E8F5E9", "edgecolor": WAGE_GREEN, "lw": 1.3},
        arrowprops={"arrowstyle": "->", "color": WAGE_GREEN, "lw": 1.3},
    )
    ax1.annotate("", xy=(2, 50.6), xytext=(1.60, 54.0), arrowprops={"arrowstyle": "->", "color": TERRACOTTA, "lw": 1.3})

    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=9.0, fontweight="bold")
    ax1.set_ylim(0, 69.5)
    ax1.set_ylabel("Checkout Total (USD)", fontsize=9.6, color=ESPRESSO_DARK)
    ax1.set_title("A. How Each $50 Trolley Splits at Checkout (2024)", fontsize=11.0, fontweight="bold", color=ESPRESSO_DARK, pad=10)
    leg_p4 = [
        mpatches.Patch(color=WAGE_GREEN, label="Gross Farm-Gate Share"),
        mpatches.Patch(color=BAR_NEUTRAL, label="Post-Farm (Whole / Avg)"),
        mpatches.Patch(color=TERRACOTTA, label="Post-Farm (Packaged)"),
    ]
    ax1.legend(handles=leg_p4, loc="upper center", bbox_to_anchor=(0.50, 0.99), ncol=2, fontsize=7.4, frameon=True, facecolor=PANEL_WHITE, edgecolor=GRID_TAN)

    # Panel B: Item-by-item breakdown (10 items, Whole Staples on top, Packaged on bottom)
    w_items = w_res["line_items"].sort_values("farm_share_cents", ascending=False).copy()
    w_items["trolley"] = "Whole"
    p_items = p_res["line_items"].sort_values("farm_share_cents", ascending=False).copy()
    p_items["trolley"] = "Packaged"

    # Reverse order so highest Whole-Staples item plots at top
    combined = pd.concat([w_items, p_items], ignore_index=True)
    # Build y positions with a clear visual gap between Whole (top 5) and Packaged (bottom 5)
    y_pos = np.array([10.4, 9.4, 8.4, 7.4, 6.4, 4.4, 3.4, 2.4, 1.4, 0.4])

    short_trolley_names = {
        "Xf1110": "Fresh Eggs ($10)",
        "Xf1103": "Beef ($15)",
        "Xf1108": "Fresh Milk ($10)",
        "Xf1113": "Fresh Fruits ($7.50)",
        "Xf1114": "Fresh Vegetables ($7.50)",
        "Xf1118": "Frozen Prepared ($10)",
        "Xf1101": "Cereals ($10)",
        "Xf1117": "Snack Foods ($10)",
        "Xf1102": "Bakery Products ($10)",
        "Xf1128": "Soft Drinks & Water ($10)",
    }

    item_labels = [short_trolley_names[c] for c in combined["account_code"]]
    post_bar_cols = [BAR_NEUTRAL if t == "Whole" else "#EF9A9A" for t in combined["trolley"]]

    ax2.barh(y_pos, combined["farm_usd"], height=0.70, color=WAGE_GREEN, edgecolor=ESPRESSO_DARK, linewidth=0.45, label="Gross Farm-Gate Share", zorder=3)
    ax2.barh(y_pos, combined["marketing_usd"], left=combined["farm_usd"], height=0.70, color=post_bar_cols, edgecolor=ESPRESSO_DARK, linewidth=0.45, label="To Factory, Logistics & Store", zorder=3)

    for yp, (_, row) in zip(y_pos, combined.iterrows()):
        total_item = float(row["spend_usd"])
        f_usd = float(row["farm_usd"])
        cents = float(row["farm_share_cents"])
        ax2.text(
            total_item + 0.30,
            yp,
            f"${f_usd:.2f} farm-gate ({cents:.1f}¢/$1)",
            va="center",
            ha="left",
            fontsize=7.9,
            fontweight="bold",
            color=WAGE_GREEN if row["trolley"] == "Whole" else TERRACOTTA,
        )

    # Section divider between the two trolleys
    ax2.axhline(5.4, color=SPINE_TAN, ls="--", lw=1.1)
    ax2.text(0.25, 11.15, "WHOLE-STAPLES TROLLEY ($50 → $24.79 farm-gate share)", fontsize=8.0, fontweight="bold", color=WAGE_GREEN)
    ax2.text(0.25, 5.02, "PACKAGED & PROCESSED TROLLEY ($50 → $4.07 farm-gate share)", fontsize=8.0, fontweight="bold", color=TERRACOTTA)

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(item_labels, fontsize=8.5, fontweight="bold")
    ax2.set_xlim(0, 23.6)
    ax2.set_ylim(-0.35, 11.65)
    ax2.set_xlabel("Item Spend Split: Farm vs. Post-Farm Chain (USD)", fontsize=9.6, color=ESPRESSO_DARK)
    ax2.set_title("B. Item-by-Item Farm Payout vs. Factory, Logistics & Store Cut", fontsize=11.0, fontweight="bold", color=ESPRESSO_DARK, pad=10)

    add_frame_text(
        fig,
        f"Two Modeled $50 U.S. Supermarket Trolleys: Whole Staples Have a {ratio:.1f}× Larger Farm-Gate Share",
        "Source: Calculated from USDA ERS 2024 U.S. Food-at-Home Aisle Marketing Bills via Itemized #02 Python Basket Calculator (src/basket_calculator.py).",
    )
    plt.tight_layout(rect=[0, 0.038, 1, 0.925])
    return fig


def package_gumroad_vault(
    charts_paths: list[Path],
    pdf_path: Path,
    proc_dir: Path,
    pbi_dir: Path,
    sql_dir: Path,
    outputs_dir: Path,
    vault_dir: Path,
) -> Path:
    """Create buyer-friendly README and package the downloadable Gumroad .zip vault."""
    readme_vault = vault_dir / "README_Grocery_Basket_Data_Vault.md"
    readme_vault.write_text(
        "# Itemized #02: The $50 Grocery Basket (Farm to Checkout) — Data & Calculator Pack\n\n"
        "**Created by Eddie Chihwai | Data Analyst (`eddiechihwai.substack.com` | `chihwai.gumroad.com`)**\n\n"
        "Thank you for downloading the **Itemized #02 Data & Calculator Pack**! Every number is drawn from official U.S. government datasets, cleaned reproducibly in Python, and verified with automated reconciliation tests.\n\n"
        "## What Is Inside This Pack\n"
        "1. `datasets/` — 7 cleaned CSV datasets:\n"
        "   - `usda_food_dollar_clean.csv` (`102,600` rows, 2007–2024 USDA Food accounts)\n"
        "   - `usda_2024_receipt_50_basket.csv` (13 supply-chain stages × 4 primary factors)\n"
        "   - `usda_farm_share_trends_2007_2024.csv` (18-year trends: Groceries vs. Restaurants vs. All Food)\n"
        "   - `usda_2024_aisle_farm_share.csv` (27 retail supermarket aisles grouped into 3 processing tiers)\n"
        "   - `bls_monthly_grocery_wages_2015_2026.csv` (143 months × 7 core BLS series in **both Metric `$/kg`, `$/L` and US `$/lb`, `$/gal`**)\n"
        "   - `bls_staples_2015_vs_2026_comparison.csv` (2015 Full-Year Avg vs. 2026 YTD Jan–Nov Avg)\n"
        "   - `sample_50_basket_receipt_output.csv` (Exported sample $50.00 receipt)\n"
        "2. `calculator/basket_calculator.py` — Run right out of the box after unzipping! Try:\n"
        "   ```bash\n"
        "   python calculator/basket_calculator.py --amount 50 --year 2024 --account Xf1100\n"
        "   ```\n"
        "   (Requires only `pandas`; works directly against `datasets/` with zero path edits.)\n"
        "3. `powerbi_star_schema/` — 5 Dimension CSVs + 2 Fact CSVs (`52,301` fact rows, zero orphan keys) + `powerbi_model_spec.md` with copy-paste DAX measures.\n"
        "4. `sql/` — Ready-to-use PostgreSQL (`01_postgres_views.sql`) and BigQuery (`02_bigquery_views.sql`) analytical views.\n"
        "5. `charts/` — All 4 high-resolution **Itemized #02** charts (PNG) + the 4-slide vector **LinkedIn PDF Carousel**.\n\n"
        "## Official Sources\n"
        "- **USDA Economic Research Service (ERS):** Food Dollar Series (March 2026 release, Ag-FEDS benchmark, 2007–2024; retrieved via Virginia Open Data Portal official mirror).\n"
        "- **U.S. Bureau of Labor Statistics (BLS Public API):** `CUUR0000SAF11` (Food at Home CPI), `CEU0500000003` (Avg Private Hourly Earnings), `APU0000708111` (Eggs), `APU0000702111` (White Bread), `APU0000709112` (Whole Milk), `APU0000FF1101` (Boneless Chicken Breast), `APU0000703112` (100% Ground Beef), Jan 2015 – Nov 2026.\n",
        encoding="utf-8",
    )

    zip_path = vault_dir / "Itemized_02_The_50_Grocery_Basket_Data_and_Calculator_Pack.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(readme_vault, arcname="README_Grocery_Basket_Data_Vault.md")
        zf.write(ROOT_DIR / "src" / "basket_calculator.py", arcname="calculator/basket_calculator.py")

        for csv_path in sorted(proc_dir.glob("*.csv")):
            zf.write(csv_path, arcname=f"datasets/{csv_path.name}")

        for csv_path in sorted(pbi_dir.glob("*.csv")):
            zf.write(csv_path, arcname=f"powerbi_star_schema/{csv_path.name}")
        zf.write(outputs_dir / "powerbi_model_spec.md", arcname="powerbi_star_schema/powerbi_model_spec.md")

        zf.write(sql_dir / "01_postgres_views.sql", arcname="sql/01_postgres_views.sql")
        zf.write(sql_dir / "02_bigquery_views.sql", arcname="sql/02_bigquery_views.sql")

        for cp in charts_paths:
            zf.write(cp, arcname=f"charts/{cp.name}")
        zf.write(pdf_path, arcname=f"charts/{pdf_path.name}")

    return zip_path


def main() -> None:
    proc_dir = ROOT_DIR / "data" / "processed"
    pbi_dir = proc_dir / "powerbi"
    sql_dir = ROOT_DIR / "sql"
    outputs_dir = ROOT_DIR / "outputs"
    charts_dir = outputs_dir / "social_charts"
    vault_dir = outputs_dir / "download_vault"
    charts_dir.mkdir(parents=True, exist_ok=True)
    vault_dir.mkdir(parents=True, exist_ok=True)

    # Load strictly verified Stage 3 processed CSVs
    df_usda_clean = pd.read_csv(proc_dir / "usda_food_dollar_clean.csv")
    receipt_2024 = pd.read_csv(proc_dir / "usda_2024_receipt_50_basket.csv")
    trends = pd.read_csv(proc_dir / "usda_farm_share_trends_2007_2024.csv")
    aisles = pd.read_csv(proc_dir / "usda_2024_aisle_farm_share.csv")
    bls_monthly = pd.read_csv(proc_dir / "bls_monthly_grocery_wages_2015_2026.csv")
    comp = pd.read_csv(proc_dir / "bls_staples_2015_vs_2026_comparison.csv")

    fig1 = build_chart1(receipt_2024, trends)
    fig2 = build_chart2(trends, aisles)
    fig3 = build_chart3(comp, bls_monthly)
    fig4 = build_chart4_bonus(df_usda_clean)

    chart_specs = [
        (fig1, charts_dir / "chart1_the_50_grocery_basket_receipt.png"),
        (fig2, charts_dir / "chart2_farmers_share_over_time_2007_2024.png"),
        (fig3, charts_dir / "chart3_staples_in_minutes_of_work_2015_vs_2026.png"),
        (fig4, charts_dir / "chart4_whole_staples_vs_packaged_50_trolley.png"),
    ]

    pdf_path = charts_dir / "Itemized_02_LinkedIn_Carousel.pdf"
    with PdfPages(pdf_path) as pdf:
        for fig, out_png in chart_specs:
            fig.savefig(out_png, dpi=180, facecolor=BG_CREAM)
            pdf.savefig(fig, facecolor=BG_CREAM)
            plt.close(fig)
            print(f"Saved chart ({out_png.stat().st_size / 1024:,.1f} KB) -> {out_png.name}")

    print(f"Saved 4-slide vector PDF ({pdf_path.stat().st_size / 1024:,.1f} KB) -> {pdf_path.name}")

    zip_path = package_gumroad_vault(
        charts_paths=[p for _, p in chart_specs],
        pdf_path=pdf_path,
        proc_dir=proc_dir,
        pbi_dir=pbi_dir,
        sql_dir=sql_dir,
        outputs_dir=outputs_dir,
        vault_dir=vault_dir,
    )
    print(f"Packaged Gumroad vault ({zip_path.stat().st_size / 1024:,.1f} KB) -> {zip_path.name}")


if __name__ == "__main__":
    main()
