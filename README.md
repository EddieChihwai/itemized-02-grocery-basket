# Itemized #02 · The $50 Grocery Basket

**Where does your grocery money go?** An analysis of the US food supply chain and the working time needed to buy everyday staples.

By **Eddie Chihwai**, Data Analyst · [Itemized on Substack](https://eddiechihwai.substack.com/)

## The findings

Using the USDA Food Dollar Series, I scaled 2024 US food-at-home spending to a hypothetical $50 bill.

- **$9.25** is attributed to the gross farm-gate share and **$40.75** to post-farm activity. The farm share includes purchased inputs and does not measure farmer profit.
- **$23.60** is attributed to employee pay and benefits across the whole supply chain.
- Two illustrative $50 trolleys have very different farm shares. Whole staples show **$24.79**, compared with **$4.07** for packaged foods.
- In a separate BLS comparison, five staples took about **35.8 minutes** of mean private-sector earnings in 2015 and **30.7 minutes** in January–November 2026. Ground beef moved in the opposite direction.

These are US estimates. The $50 examples are modeled allocations, and the wage comparison cannot establish affordability for every household.

![Modeled US grocery spending allocation](outputs/social_charts/chart1_the_50_grocery_basket_receipt.png)

## Explore the analysis

| Resource | What to look for |
| --- | --- |
| [Article draft](docs/06_substack_article.md) | The story and its South African perspective |
| [Executive brief](docs/04_executive_brief.md) | Findings, definitions and numbers |
| [Publication audit](docs/05_pre_publication_audit.md) | Reconciliation, rounding and limits on claims |
| [Data preparation](docs/02_eda_and_cleaning.md) | Cleaning decisions and exploratory analysis |
| [Power BI handoff](outputs/powerbi_model_spec.md) | Model relationships and DAX guidance |
| [PostgreSQL](sql/01_postgres_views.sql) · [BigQuery](sql/02_bigquery_views.sql) | SQL views |
| [Chart gallery](outputs/social_charts/) | Four charts and the LinkedIn carousel |

![Whole staples versus packaged foods](outputs/social_charts/chart4_whole_staples_vs_packaged_50_trolley.png)

## Reproduce the work

Use Python 3.11 or later. From the project folder, create a virtual environment and install the dependencies.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python src/build_datasets.py
.\.venv\Scripts\python -m pytest tests -v
~~~

On macOS or Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python`.

To calculate a different modeled receipt or regenerate the charts:

~~~powershell
.\.venv\Scripts\python src/basket_calculator.py --amount 50 --year 2024 --account Xf1100 --export-csv
.\.venv\Scripts\python src/build_stage4_assets.py
~~~

The build reads the source files in `data/raw/` and writes derived files to `data/processed/`. The chart build also regenerates the carousel and download package in `outputs/`.

## Data and method

- [USDA ERS Food Dollar Series](https://www.ers.usda.gov/data-products/food-dollar-series/) provides annual domestic food spending allocations for 2007–2024. The headline uses food at home.
- [BLS data](https://www.bls.gov/data/) supplies monthly US retail prices and mean private-sector hourly earnings. The 2026 comparison covers January–November. Work minutes equal price divided by hourly earnings, multiplied by 60.
- The trolley examples use selected spending weights and USDA category shares. Different weights produce different results. The two datasets answer separate questions.

The project follows the [PACE plan](docs/01_plan.md) through analysis, construction and publication. See [construction notes](docs/03_construction_and_powerbi.md) for details.

## Project layout

~~~text
data/raw/          Original source files
data/processed/    Derived tables and Power BI inputs
docs/              Research notes, audit and article
notebooks/         Exploratory and construction notebooks
sql/               PostgreSQL and BigQuery views
src/               Data build, calculator and chart scripts
tests/             Automated checks
outputs/           Charts, Power BI specification and download package
~~~
