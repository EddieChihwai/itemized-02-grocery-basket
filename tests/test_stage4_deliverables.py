"""
Automated Stage 4 Deliverable & Gumroad Pack Portability Tests
Itemized #02: The $50 Grocery Basket (Farm to Checkout)

Run:
    uv run --with pytest --with pandas python -m pytest tests/ -v
"""

from __future__ import annotations

import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CHARTS_DIR = ROOT_DIR / "outputs" / "social_charts"
VAULT_DIR = ROOT_DIR / "outputs" / "download_vault"

EXPECTED_CHARTS = [
    "chart1_the_50_grocery_basket_receipt.png",
    "chart2_farmers_share_over_time_2007_2024.png",
    "chart3_staples_in_minutes_of_work_2015_vs_2026.png",
    "chart4_whole_staples_vs_packaged_50_trolley.png",
]


def _png_dimensions(path: Path) -> tuple[int, int]:
    """Read width and height directly from a PNG file's IHDR header."""
    with path.open("rb") as f:
        sig = f.read(8)
        assert sig == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a valid PNG"
        _length = f.read(4)
        chunk_type = f.read(4)
        assert chunk_type == b"IHDR", f"Missing IHDR chunk in {path.name}"
        width, height = struct.unpack(">II", f.read(8))
    return width, height


def test_four_branded_charts_exist_and_nonempty():
    for fname in EXPECTED_CHARTS:
        path = CHARTS_DIR / fname
        assert path.exists(), f"Missing chart: {path}"
        assert path.stat().st_size > 80_000, f"Chart unexpectedly small: {fname} ({path.stat().st_size} bytes)"
        w, h = _png_dimensions(path)
        assert w >= 2000 and h >= 900, f"Chart resolution too low: {fname} ({w}x{h})"


def test_linkedin_4_slide_pdf_carousel():
    pdf_path = CHARTS_DIR / "Itemized_02_LinkedIn_Carousel.pdf"
    assert pdf_path.exists(), f"Missing LinkedIn PDF carousel: {pdf_path}"
    data = pdf_path.read_bytes()
    assert data.startswith(b"%PDF"), "Carousel is not a valid PDF file"
    counts = [int(m) for m in re.findall(rb"/Count\s+(\d+)", data)]
    assert 4 in counts, f"Expected 4 pages in LinkedIn PDF carousel, found /Count values: {counts}"


def test_gumroad_cover_exact_1280x720():
    cover_path = VAULT_DIR / "gumroad_cover_itemized_02.png"
    assert cover_path.exists(), f"Missing Gumroad cover: {cover_path}"
    w, h = _png_dimensions(cover_path)
    assert (w, h) == (1280, 720), f"Expected 1280x720 Gumroad cover, got {w}x{h}"


def test_gumroad_zip_contents_and_portable_calculator(tmp_path: Path):
    zip_path = VAULT_DIR / "Itemized_02_The_50_Grocery_Basket_Data_and_Calculator_Pack.zip"
    assert zip_path.exists(), f"Missing Gumroad zip pack: {zip_path}"

    with zipfile.ZipFile(zip_path, "r") as zf:
        assert zf.testzip() is None, "Corrupted file inside Gumroad zip!"
        names = set(zf.namelist())

        required = {
            "README_Grocery_Basket_Data_Vault.md",
            "calculator/basket_calculator.py",
            "powerbi_star_schema/powerbi_model_spec.md",
            "sql/01_postgres_views.sql",
            "sql/02_bigquery_views.sql",
            "charts/Itemized_02_LinkedIn_Carousel.pdf",
        }
        for c in EXPECTED_CHARTS:
            required.add(f"charts/{c}")
        missing = required - names
        assert not missing, f"Missing files in Gumroad zip: {missing}"

        dataset_csvs = [n for n in names if n.startswith("datasets/") and n.endswith(".csv")]
        pbi_csvs = [n for n in names if n.startswith("powerbi_star_schema/") and n.endswith(".csv")]
        assert len(dataset_csvs) == 7, f"Expected 7 datasets CSVs, found {len(dataset_csvs)}"
        assert len(pbi_csvs) == 7, f"Expected 7 Power BI CSVs, found {len(pbi_csvs)}"

        # Extract zip into an isolated temp folder and run the bundled calculator
        zf.extractall(tmp_path)

    proc = subprocess.run(
        [sys.executable, str(tmp_path / "calculator" / "basket_calculator.py"), "--amount", "50", "--year", "2024"],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"Portable calculator failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    assert "9.25" in proc.stdout, f"Expected $9.25 farm share in calculator output:\n{proc.stdout}"
    assert "24.79" in proc.stdout and "4.07" in proc.stdout
