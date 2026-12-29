-- =============================================================================
-- Itemized #02: The $50 Grocery Basket (Farm to Checkout)
-- Author: Eddie Chihwai — Data Analyst (eddiechihwai.substack.com)
-- Target Engine: PostgreSQL 14+ (read-only analytical VIEWs for Power BI / BI)
--
-- Assumptions:
--   Raw/processed CSVs from data/processed/powerbi/ are loaded into schema
--   `itemized_02` as base tables matching the CSV filenames:
--     dim_date, dim_usda_account, dim_industry_category, dim_primary_factor,
--     dim_bls_series, fact_usda_food_dollar, fact_bls_grocery_monthly.
--
-- PostgreSQL Standards Applied:
--   - Exact NUMERIC(12,2) / NUMERIC(12,4) for financial & price columns (never FLOAT)
--   - Modular CTEs (WITH ...) with commented grain at each step
--   - Explicit INNER JOIN / LEFT JOIN and explicit :: casts
--   - DATE_TRUNC('month', ...) for monthly rollups
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS itemized_02;

-- 1. Dimension Views (Unique primary keys, zero nulls)
CREATE OR REPLACE VIEW itemized_02.vw_dim_date AS
-- Grain: 1 row = 1 calendar month (2007-01-01 to 2026-12-01, 240 rows)
SELECT
    date_key::DATE AS date_key,
    year::INT AS year,
    quarter::TEXT AS quarter,
    month_num::INT AS month_num,
    month_name::TEXT AS month_name,
    year_month::TEXT AS year_month,
    is_annual_anchor::BOOLEAN AS is_annual_anchor,
    comparison_period::TEXT AS comparison_period,
    era_label::TEXT AS era_label
FROM itemized_02.dim_date;

CREATE OR REPLACE VIEW itemized_02.vw_dim_usda_account AS
-- Grain: 1 row = 1 USDA Food account (Xf* code)
SELECT
    account_code::TEXT AS account_code,
    account_name::TEXT AS account_name,
    channel::TEXT AS channel,
    aggregation::TEXT AS aggregation,
    is_retail_aisle::BOOLEAN AS is_retail_aisle,
    processing_tier::TEXT AS processing_tier
FROM itemized_02.dim_usda_account;

CREATE OR REPLACE VIEW itemized_02.vw_dim_industry_category AS
-- Grain: 1 row = 1 USDA supply-chain category (19 categories)
SELECT
    category_id::INT AS category_id,
    category_name::TEXT AS category_name,
    plain_english_name::TEXT AS plain_english_name,
    macro_bucket::TEXT AS macro_bucket,
    is_industry_detail::BOOLEAN AS is_industry_detail,
    display_order::INT AS display_order
FROM itemized_02.dim_industry_category;

CREATE OR REPLACE VIEW itemized_02.vw_dim_primary_factor AS
-- Grain: 1 row = 1 USDA primary factor (Total + 4 factor components)
SELECT
    value_type_id::INT AS value_type_id,
    value_type_desc::TEXT AS value_type_desc,
    plain_english_factor::TEXT AS plain_english_factor,
    is_factor_component::BOOLEAN AS is_factor_component
FROM itemized_02.dim_primary_factor;

CREATE OR REPLACE VIEW itemized_02.vw_dim_bls_series AS
-- Grain: 1 row = 1 core BLS series (7 series)
SELECT
    series_id::TEXT AS series_id,
    series_name::TEXT AS series_name,
    series_group::TEXT AS series_group,
    us_unit::TEXT AS us_unit,
    metric_unit::TEXT AS metric_unit,
    unit_conversion_divisor::NUMERIC(12,6) AS unit_conversion_divisor,
    display_order::INT AS display_order
FROM itemized_02.dim_bls_series;

-- 2. Fact Views (Exact numeric types, declared single grain)
CREATE OR REPLACE VIEW itemized_02.vw_fact_usda_food_dollar AS
-- Grain: 1 row = (date_key [YYYY-01-01], account_code, concept, category_id, value_type_id)
SELECT
    date_key::DATE AS date_key,
    year::INT AS year,
    account_code::TEXT AS account_code,
    concept::TEXT AS concept,
    category_id::INT AS category_id,
    value_type_id::INT AS value_type_id,
    cents_per_food_dollar::NUMERIC(12,2) AS cents_per_food_dollar,
    usd_per_50_basket::NUMERIC(12,2) AS usd_per_50_basket,
    million_usd::NUMERIC(14,2) AS million_usd
FROM itemized_02.fact_usda_food_dollar;

CREATE OR REPLACE VIEW itemized_02.vw_fact_bls_grocery_monthly AS
-- Grain: 1 row = (date_key [YYYY-MM-01], series_id)
SELECT
    DATE_TRUNC('month', date_key::DATE)::DATE AS date_key,
    series_id::TEXT AS series_id,
    raw_value::NUMERIC(12,4) AS raw_value,
    price_us::NUMERIC(12,4) AS price_us,
    price_metric::NUMERIC(12,4) AS price_metric,
    hourly_wage_usd::NUMERIC(12,2) AS hourly_wage_usd,
    work_minutes_us::NUMERIC(12,2) AS work_minutes_us,
    work_minutes_metric::NUMERIC(12,2) AS work_minutes_metric
FROM itemized_02.fact_bls_grocery_monthly;

-- 3. Analytical Mart View: 2024 $50 Grocery Basket Receipt (Food-at-Home)
CREATE OR REPLACE VIEW itemized_02.vw_50_basket_receipt_2024 AS
WITH industry_totals AS (
    -- Grain: 1 row = 1 supply-chain industry stage (13 stages, Category 2..14)
    SELECT
        f.year,
        f.category_id,
        c.category_name AS industry_group,
        c.plain_english_name AS plain_english_group,
        c.macro_bucket,
        f.cents_per_food_dollar,
        ROUND((f.cents_per_food_dollar / 100.0) * 50.0, 2)::NUMERIC(12,2) AS usd_per_50_basket
    FROM itemized_02.vw_fact_usda_food_dollar AS f
    INNER JOIN itemized_02.vw_dim_industry_category AS c
        ON f.category_id = c.category_id
    WHERE f.year = 2024
      AND f.account_code = 'Xf1100'
      AND f.concept = 'Industry group bill'
      AND c.is_industry_detail = TRUE
),
primary_factors_pivoted AS (
    -- Grain: 1 row = 1 supply-chain industry stage pivoted across 4 primary factors
    SELECT
        f.category_id,
        SUM(CASE WHEN p.value_type_id = 2 THEN f.cents_per_food_dollar ELSE 0 END)::NUMERIC(12,2) AS salary_benefits_cents,
        SUM(CASE WHEN p.value_type_id = 3 THEN f.cents_per_food_dollar ELSE 0 END)::NUMERIC(12,2) AS property_income_cents,
        SUM(CASE WHEN p.value_type_id = 4 THEN f.cents_per_food_dollar ELSE 0 END)::NUMERIC(12,2) AS output_taxes_cents,
        SUM(CASE WHEN p.value_type_id = 5 THEN f.cents_per_food_dollar ELSE 0 END)::NUMERIC(12,2) AS imported_inputs_cents
    FROM itemized_02.vw_fact_usda_food_dollar AS f
    INNER JOIN itemized_02.vw_dim_primary_factor AS p
        ON f.value_type_id = p.value_type_id
    WHERE f.year = 2024
      AND f.account_code = 'Xf1100'
      AND f.concept = 'Industry group by primary factor'
      AND p.is_factor_component = TRUE
    GROUP BY f.category_id
)
-- Final Grain: 1 row = 1 supermarket supply-chain stage (13 rows; sums to ~100.1 cents / $50.05)
SELECT
    i.year,
    i.category_id,
    i.industry_group,
    i.plain_english_group,
    i.macro_bucket,
    i.cents_per_food_dollar,
    i.usd_per_50_basket,
    pf.salary_benefits_cents,
    pf.property_income_cents,
    pf.output_taxes_cents,
    pf.imported_inputs_cents,
    ROUND((pf.salary_benefits_cents / 100.0) * 50.0, 2)::NUMERIC(12,2) AS salary_benefits_usd_50,
    ROUND((pf.property_income_cents / 100.0) * 50.0, 2)::NUMERIC(12,2) AS property_income_usd_50,
    ROUND((pf.output_taxes_cents / 100.0) * 50.0, 2)::NUMERIC(12,2) AS output_taxes_usd_50,
    ROUND((pf.imported_inputs_cents / 100.0) * 50.0, 2)::NUMERIC(12,2) AS imported_inputs_usd_50
FROM industry_totals AS i
LEFT JOIN primary_factors_pivoted AS pf
    ON i.category_id = pf.category_id
ORDER BY i.cents_per_food_dollar DESC;

-- 4. Analytical Mart View: 5 Staples in Minutes of Work (2015 Full Year vs. 2026 YTD Jan-Nov)
CREATE OR REPLACE VIEW itemized_02.vw_staples_work_minutes_2015_vs_2026 AS
WITH period_wages AS (
    -- Grain: 1 row = 1 comparison period ('2015 Full Year' or '2026 YTD (Jan-Nov)')
    SELECT
        d.comparison_period,
        AVG(f.raw_value)::NUMERIC(12,4) AS avg_hourly_wage_usd
    FROM itemized_02.vw_fact_bls_grocery_monthly AS f
    INNER JOIN itemized_02.vw_dim_date AS d
        ON f.date_key = d.date_key
    WHERE f.series_id = 'CEU0500000003'
      AND d.comparison_period IN ('2015 Full Year', '2026 YTD (Jan-Nov)')
    GROUP BY d.comparison_period
),
period_staples AS (
    -- Grain: 1 row = (series_id, comparison_period)
    SELECT
        f.series_id,
        s.series_name,
        s.us_unit,
        s.metric_unit,
        d.comparison_period,
        COUNT(f.price_us)::INT AS months_observed,
        AVG(f.price_us)::NUMERIC(12,4) AS avg_price_us,
        AVG(f.price_metric)::NUMERIC(12,4) AS avg_price_metric
    FROM itemized_02.vw_fact_bls_grocery_monthly AS f
    INNER JOIN itemized_02.vw_dim_date AS d
        ON f.date_key = d.date_key
    INNER JOIN itemized_02.vw_dim_bls_series AS s
        ON f.series_id = s.series_id
    WHERE s.series_group = 'Grocery Staple'
      AND d.comparison_period IN ('2015 Full Year', '2026 YTD (Jan-Nov)')
    GROUP BY f.series_id, s.series_name, s.us_unit, s.metric_unit, d.comparison_period
),
staples_with_minutes AS (
    -- Grain: 1 row = (series_id, comparison_period) with work minutes
    SELECT
        ps.series_id,
        ps.series_name,
        ps.us_unit,
        ps.metric_unit,
        ps.comparison_period,
        ps.months_observed,
        ps.avg_price_us,
        ps.avg_price_metric,
        pw.avg_hourly_wage_usd,
        ((ps.avg_price_us / NULLIF(pw.avg_hourly_wage_usd, 0)) * 60.0)::NUMERIC(12,4) AS work_minutes_us
    FROM period_staples AS ps
    INNER JOIN period_wages AS pw
        ON ps.comparison_period = pw.comparison_period
)
-- Final Grain: 1 row = 1 core staple (5 rows)
SELECT
    a.series_id,
    a.series_name AS staple_name,
    a.us_unit,
    a.metric_unit,
    a.months_observed AS months_2015,
    b.months_observed AS months_2026_ytd,
    a.avg_price_us AS price_2015_us,
    b.avg_price_us AS price_2026_ytd_us,
    a.avg_price_metric AS price_2015_metric,
    b.avg_price_metric AS price_2026_ytd_metric,
    ROUND(((b.avg_price_us / NULLIF(a.avg_price_us, 0)) - 1.0) * 100.0, 2)::NUMERIC(12,2) AS nominal_change_pct,
    a.work_minutes_us AS work_mins_2015_us,
    b.work_minutes_us AS work_mins_2026_ytd_us,
    ROUND(b.work_minutes_us - a.work_minutes_us, 2)::NUMERIC(12,2) AS work_mins_diff,
    ROUND(((b.work_minutes_us / NULLIF(a.work_minutes_us, 0)) - 1.0) * 100.0, 2)::NUMERIC(12,2) AS work_mins_change_pct
FROM staples_with_minutes AS a
INNER JOIN staples_with_minutes AS b
    ON a.series_id = b.series_id
WHERE a.comparison_period = '2015 Full Year'
  AND b.comparison_period = '2026 YTD (Jan-Nov)'
ORDER BY b.work_minutes_us DESC;
