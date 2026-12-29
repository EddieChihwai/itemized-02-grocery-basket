# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "matplotlib",
# ]
# ///
"""Generate a clean 1280x720 (16:9) Gumroad cover image for Itemized #02."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt

plt.rcParams["text.parse_math"] = False
plt.rcParams["font.family"] = "DejaVu Sans"


def main() -> None:
    proj = Path(__file__).resolve().parents[1]
    out_dir = proj / "outputs" / "download_vault"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "gumroad_cover_itemized_02.png"

    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
    fig.patch.set_facecolor("#FAF6F0")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Top terracotta accent bar
    ax.add_patch(patches.Rectangle((0, 96.5), 100, 3.5, facecolor="#D84315", edgecolor="none"))

    # Brand pill
    ax.add_patch(
        patches.FancyBboxPatch(
            (6, 82),
            26,
            7.2,
            boxstyle="round,pad=0.6,rounding_size=1.5",
            facecolor="#2C1A12",
            edgecolor="none",
        )
    )
    ax.text(
        19,
        85.6,
        "ITEMIZED  •  ISSUE #02",
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#FAF6F0",
    )

    # Main headline (left column)
    ax.text(
        6,
        71,
        "The $50 Grocery Basket:\nData & Calculator Pack",
        ha="left",
        va="top",
        fontsize=29,
        fontweight="bold",
        color="#2C1A12",
        linespacing=1.24,
    )
    ax.text(
        6,
        46.5,
        "18 years of USDA Food Dollar data (2007–2024) + 143 months\nof U.S. BLS prices & wages (2015–2026) in Metric (kg/L) & US (lb/gal)",
        ha="left",
        va="top",
        fontsize=13.2,
        color="#5D4037",
        linespacing=1.4,
    )

    # Bullet inclusions
    bullets = [
        "✓  7 Cleaned CSVs + 27-Aisle Processing Tier Breakdown",
        "✓  Custom Python $50 Grocery Basket Receipt Calculator",
        "✓  Power BI Star-Schema Tables + PostgreSQL & BigQuery SQL",
        "✓  4 Branded Itemized Charts + 4-Slide LinkedIn PDF Carousel",
    ]
    y_b = 31.5
    for line in bullets:
        ax.text(6, y_b, line, ha="left", va="center", fontsize=12.1, fontweight="bold", color="#2C1A12")
        y_b -= 5.6

    # Right visual receipt card
    card = patches.FancyBboxPatch(
        (63, 14),
        31,
        74,
        boxstyle="round,pad=1.0,rounding_size=2.2",
        facecolor="#FFFFFF",
        edgecolor="#D7CCC8",
        linewidth=1.8,
    )
    ax.add_patch(card)
    ax.text(78.5, 82.5, "ITEMIZED RECEIPT", ha="center", va="center", fontsize=12.5, fontweight="bold", color="#8D6E63")
    ax.text(78.5, 76.5, "Typical $50 Grocery Bill", ha="center", va="center", fontsize=13.6, fontweight="bold", color="#2C1A12")
    ax.plot([66, 91], [72.0, 72.0], color="#E0D6CC", lw=1.2, ls="--")

    receipt_lines = [
        ("Supermarket Store", "$14.50", "#D84315"),
        ("Factories & Packaging", "$13.85", "#EF6C00"),
        ("Wholesale & Trucking", "$8.90", "#0277BD"),
        ("Farm & Ag Inputs", "$7.50", "#2E7D32"),
        ("Energy, Finance & Ads", "$5.30", "#607D8B"),
    ]
    yr = 65.5
    for label, amt, col in receipt_lines:
        ax.text(66.2, yr, label, ha="left", va="center", fontsize=11.3, color="#3E2723")
        ax.text(90.8, yr, amt, ha="right", va="center", fontsize=12.0, fontweight="bold", color=col)
        yr -= 7.8

    ax.plot([66, 91], [27.0, 27.0], color="#2C1A12", lw=1.5)
    ax.text(66.2, 22.0, "CHECKOUT TOTAL", ha="left", va="center", fontsize=12.4, fontweight="bold", color="#2C1A12")
    ax.text(90.8, 22.0, "$50.00*", ha="right", va="center", fontsize=14.6, fontweight="bold", color="#D84315")
    ax.text(
        78.5,
        16.8,
        "(Gross Farm-Gate Share = $9.25 / 18.5%!)",
        ha="center",
        va="center",
        fontsize=9.4,
        fontweight="bold",
        color="#2E7D32",
    )

    # Footer
    ax.text(6, 4.8, "By Eddie Chihwai  •  Data Analyst", ha="left", va="center", fontsize=12, fontweight="bold", color="#5D4037")
    ax.text(94, 4.8, "*USDA 1-dec stages sum to $50.05", ha="right", va="center", fontsize=9.2, color="#8D6E63")

    fig.savefig(out_path, dpi=100, facecolor="#FAF6F0")
    plt.close(fig)
    print("Saved Gumroad cover:", out_path)


if __name__ == "__main__":
    main()
