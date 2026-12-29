-- =============================================================================
-- Itemized #02: The $50 Grocery Basket (Farm to Checkout)
-- Author: Eddie Chihwai — Data Analyst (eddiechihwai.substack.com)
-- Target Engine: Google BigQuery (Standard SQL)
--
-- Power BI Connection Advice:
--   Use **Import Mode** (NOT DirectQuery). Total Star-Schema size is only
--   ~52,500 rows (<5 MB), so Import Mode delivers instant visual refreshes and
--   zero repeated BigQuery scan costs on every slicer click.
--
-- BigQuery Standards Applied:
--   - Explicit column lists (no SELECT *), backtick-quoted identifiers
--   - Early partition date filters on date_key
--   - DATE_TRUNC(date_key, MONTH) for time rollups
--   - [Bridge Concept] SAFE_DIVIDE(a, b): BigQuery's safe division helper that
--     returns NULL instead of crashing your query if the denominator is 0.
-- =============================================================================

-- 1. 2024 $50 Grocery Basket Receipt View (Food-at-Home, Xf1100)
CREATE OR REPLACE VIEW `itemized_02.vw_50_basket_receipt_2024` AS
WITH industry_totals AS (
  -- Grain: 1 row = 1 supply-chain industry stage (13 stages, Category 2..14)
  SELECT
    f.`year`,
    f.`category_id`,
    c.`category_name` AS `industry_group`,
    c.`plain_english_name` AS `plain_english_group`,
    c.`macro_bucket`,
    f.`cents_per_food_dollar`,
    ROUND(SAFE_DIVIDE(f.`cents_per_food_dollar`, 100.0) * 50.0, 2) AS `usd_per_50_basket`
  FROM `itemized_02.fact_usda_food_dollar` AS f
  INNER JOIN `itemized_02.dim_industry_category` AS c
    ON f.`category_id` = c.`category_id`
  WHERE f.`date_key` = DATE '2024-01-01'
    AND f.`account_code` = 'Xf1100'
    AND f.`concept` = 'Industry group bill'
    AND c.`is_industry_detail` = TRUE
),
primary_factors AS (
  -- Grain: 1 row = 1 supply-chain stage pivoted across 4 primary factors
  SELECT
    f.`category_id`,
    SUM(IF(p.`value_type_id` = 2, f.`cents_per_food_dollar`, 0)) AS `salary_benefits_cents`,
    SUM(IF(p.`value_type_id` = 3, f.`cents_per_food_dollar`, 0)) AS `property_income_cents`,
    SUM(IF(p.`value_type_id` = 4, f.`cents_per_food_dollar`, 0)) AS `output_taxes_cents`,
    SUM(IF(p.`value_type_id` = 5, f.`cents_per_food_dollar`, 0)) AS `imported_inputs_cents`
  FROM `itemized_02.fact_usda_food_dollar` AS f
  INNER JOIN `itemized_02.dim_primary_factor` AS p
    ON f.`value_type_id` = p.`value_type_id`
  WHERE f.`date_key` = DATE '2024-01-01'
    AND f.`account_code` = 'Xf1100'
    AND f.`concept` = 'Industry group by primary factor'
    AND p.`is_factor_component` = TRUE
  GROUP BY f.`category_id`
)
SELECT
  i.`year`,
  i.`category_id`,
  i.`industry_group`,
  i.`plain_english_group`,
  i.`macro_bucket`,
  i.`cents_per_food_dollar`,
  i.`usd_per_50_basket`,
  pf.`salary_benefits_cents`,
  pf.`property_income_cents`,
  pf.`output_taxes_cents`,
  pf.`imported_inputs_cents`,
  ROUND(SAFE_DIVIDE(pf.`salary_benefits_cents`, 100.0) * 50.0, 2) AS `salary_benefits_usd_50`,
  ROUND(SAFE_DIVIDE(pf.`property_income_cents`, 100.0) * 50.0, 2) AS `property_income_usd_50`,
  ROUND(SAFE_DIVIDE(pf.`output_taxes_cents`, 100.0) * 50.0, 2) AS `output_taxes_usd_50`,
  ROUND(SAFE_DIVIDE(pf.`imported_inputs_cents`, 100.0) * 50.0, 2) AS `imported_inputs_usd_50`
FROM industry_totals AS i
LEFT JOIN primary_factors AS pf
  ON i.`category_id` = pf.`category_id`
ORDER BY i.`cents_per_food_dollar` DESC;

-- 2. Monthly BLS Staples & Wages View (Early Partition Filter)
CREATE OR REPLACE VIEW `itemized_02.vw_fact_bls_grocery_monthly` AS
-- Grain: 1 row = (month, series_id) for 2015-01-01 through 2026-12-31
SELECT
  DATE_TRUNC(f.`date_key`, MONTH) AS `month_date`,
  f.`series_id`,
  s.`series_name`,
  s.`us_unit`,
  s.`metric_unit`,
  f.`raw_value`,
  f.`price_us`,
  f.`price_metric`,
  f.`hourly_wage_usd`,
  ROUND(SAFE_DIVIDE(f.`price_us`, f.`hourly_wage_usd`) * 60.0, 2) AS `work_minutes_us`,
  ROUND(SAFE_DIVIDE(f.`price_metric`, f.`hourly_wage_usd`) * 60.0, 2) AS `work_minutes_metric`
FROM `itemized_02.fact_bls_grocery_monthly` AS f
INNER JOIN `itemized_02.dim_bls_series` AS s
  ON f.`series_id` = s.`series_id`
WHERE f.`date_key` BETWEEN DATE '2015-01-01' AND DATE '2026-12-31';

-- 3. 5 Staples in Minutes of Work: 2015 Full Year vs. 2026 YTD (Jan-Nov)
CREATE OR REPLACE VIEW `itemized_02.vw_staples_work_minutes_2015_vs_2026` AS
WITH period_wages AS (
  -- Grain: 1 row = 1 comparison period
  SELECT
    d.`comparison_period`,
    AVG(f.`raw_value`) AS `avg_hourly_wage_usd`
  FROM `itemized_02.fact_bls_grocery_monthly` AS f
  INNER JOIN `itemized_02.dim_date` AS d
    ON f.`date_key` = d.`date_key`
  WHERE f.`date_key` BETWEEN DATE '2015-01-01' AND DATE '2026-11-01'
    AND f.`series_id` = 'CEU0500000003'
    AND d.`comparison_period` IN ('2015 Full Year', '2026 YTD (Jan-Nov)')
  GROUP BY d.`comparison_period`
),
period_staples AS (
  -- Grain: 1 row = (series_id, comparison_period)
  SELECT
    f.`series_id`,
    s.`series_name`,
    s.`us_unit`,
    s.`metric_unit`,
    d.`comparison_period`,
    COUNT(f.`price_us`) AS `months_observed`,
    AVG(f.`price_us`) AS `avg_price_us`,
    AVG(f.`price_metric`) AS `avg_price_metric`
  FROM `itemized_02.fact_bls_grocery_monthly` AS f
  INNER JOIN `itemized_02.dim_date` AS d
    ON f.`date_key` = d.`date_key`
  INNER JOIN `itemized_02.dim_bls_series` AS s
    ON f.`series_id` = s.`series_id`
  WHERE f.`date_key` BETWEEN DATE '2015-01-01' AND DATE '2026-11-01'
    AND s.`series_group` = 'Grocery Staple'
    AND d.`comparison_period` IN ('2015 Full Year', '2026 YTD (Jan-Nov)')
  GROUP BY f.`series_id`, s.`series_name`, s.`us_unit`, s.`metric_unit`, d.`comparison_period`
),
staples_with_minutes AS (
  SELECT
    ps.`series_id`,
    ps.`series_name`,
    ps.`us_unit`,
    ps.`metric_unit`,
    ps.`comparison_period`,
    ps.`months_observed`,
    ps.`avg_price_us`,
    ps.`avg_price_metric`,
    SAFE_DIVIDE(ps.`avg_price_us`, pw.`avg_hourly_wage_usd`) * 60.0 AS `work_minutes_us`
  FROM period_staples AS ps
  INNER JOIN period_wages AS pw
    ON ps.`comparison_period` = pw.`comparison_period`
)
SELECT
  a.`series_id`,
  a.`series_name` AS `staple_name`,
  a.`us_unit`,
  a.`metric_unit`,
  a.`months_observed` AS `months_2015`,
  b.`months_observed` AS `months_2026_ytd`,
  ROUND(a.`avg_price_us`, 4) AS `price_2015_us`,
  ROUND(b.`avg_price_us`, 4) AS `price_2026_ytd_us`,
  ROUND(a.`avg_price_metric`, 4) AS `price_2015_metric`,
  ROUND(b.`avg_price_metric`, 4) AS `price_2026_ytd_metric`,
  ROUND((SAFE_DIVIDE(b.`avg_price_us`, a.`avg_price_us`) - 1.0) * 100.0, 2) AS `nominal_change_pct`,
  ROUND(a.`work_minutes_us`, 2) AS `work_mins_2015_us`,
  ROUND(b.`work_minutes_us`, 2) AS `work_mins_2026_ytd_us`,
  ROUND(b.`work_minutes_us` - a.`work_minutes_us`, 2) AS `work_mins_diff`,
  ROUND((SAFE_DIVIDE(b.`work_minutes_us`, a.`work_minutes_us`) - 1.0) * 100.0, 2) AS `work_mins_change_pct`
FROM staples_with_minutes AS a
INNER JOIN staples_with_minutes AS b
  ON a.`series_id` = b.`series_id`
WHERE a.`comparison_period` = '2015 Full Year'
  AND b.`comparison_period` = '2026 YTD (Jan-Nov)'
ORDER BY b.`work_minutes_us` DESC;
