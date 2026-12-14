-- ============================================================================
-- oracle_queries.sql: 12 Analytical Queries for Sales Performance Dashboard
-- Target: Oracle SQL (19c / 21c / 23ai / 26ai)
-- Demonstrates: SELECT, WHERE, ORDER BY, GROUP BY, HAVING, JOIN, LEFT JOIN,
--   CASE WHEN, Aggregates, MEDIAN, Subqueries, CTEs, RANK, ROW_NUMBER, LAG
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Query 1: Volume and Gross/Net Revenue by Product Category
-- Business Question: How many orders and how much revenue does each product category generate?
-- Explanation: Joins FACT_SALES to DIM_PRODUCT and aggregates volume, gross sales, and net sales.
-- Expected Output Columns: product_category, order_count, total_gross_sales, total_net_sales, avg_order_value
-- ----------------------------------------------------------------------------
SELECT
    p.product_category,
    COUNT(DISTINCT f.sales_id)    AS order_count,
    ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
    ROUND(SUM(f.net_sales), 2)    AS total_net_sales,
    ROUND(AVG(f.sales_amount), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_category
ORDER BY total_gross_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 2: Average and Median Order Value by Customer Segment
-- Business Question: How do mean and median basket values compare across Gender and Age Group?
-- Explanation: Uses Oracle MEDIAN() alongside AVG() across customer demographic segments.
-- Expected Output Columns: customer_gender, age_group, order_count, avg_order_value, median_order_value
-- ----------------------------------------------------------------------------
SELECT
    s.customer_gender,
    s.age_group,
    COUNT(DISTINCT f.sales_id)       AS order_count,
    ROUND(AVG(f.sales_amount), 2)    AS avg_order_value,
    ROUND(MEDIAN(f.sales_amount), 2) AS median_order_value
FROM fact_sales f
JOIN dim_customer_segment s ON f.segment_id = s.segment_id
GROUP BY s.customer_gender, s.age_group
ORDER BY s.customer_gender, s.age_group;

-- ----------------------------------------------------------------------------
-- Query 3: Discount Rate and High-Discount Order Share by Category (CASE WHEN)
-- Business Question: Which categories carry the highest discount rate and share of high-discount orders (>$35)?
-- Explanation: Uses conditional aggregation (CASE WHEN) and NULLIF zero-division protection.
-- Expected Output Columns: product_category, order_count, high_discount_orders, high_discount_share_pct, discount_rate_pct
-- ----------------------------------------------------------------------------
SELECT
    p.product_category,
    COUNT(f.sales_id) AS order_count,
    SUM(CASE WHEN f.discount_amount > 35 THEN 1 ELSE 0 END) AS high_discount_orders,
    ROUND(
        SUM(CASE WHEN f.discount_amount > 35 THEN 1 ELSE 0 END) / NULLIF(COUNT(f.sales_id), 0) * 100,
        2
    ) AS high_discount_share_pct,
    ROUND(SUM(f.discount_amount) / NULLIF(SUM(f.sales_amount), 0) * 100, 2) AS discount_rate_pct
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_category
ORDER BY discount_rate_pct DESC;

-- ----------------------------------------------------------------------------
-- Query 4: Quarterly and Monthly Sales Trend with Daily Run-Rate
-- Business Question: What are the monthly and quarterly revenue patterns and daily run-rates?
-- Explanation: Aggregates FACT_SALES by DIM_DATE calendar hierarchy to normalize partial months.
-- Expected Output Columns: year_num, quarter_num, year_month, order_count, active_days, gross_sales, daily_run_rate
-- ----------------------------------------------------------------------------
SELECT
    d.year_num,
    d.quarter_num,
    d.year_month,
    COUNT(DISTINCT f.sales_id) AS order_count,
    COUNT(DISTINCT d.date_key) AS active_days,
    ROUND(SUM(f.sales_amount), 2) AS gross_sales,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT d.date_key), 0), 2) AS daily_run_rate
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_num, d.quarter_num, d.year_month
ORDER BY d.year_num, d.year_month;

-- ----------------------------------------------------------------------------
-- Query 5: Top 5 and Bottom 5 Product Categories Overall (RANK and ROW_NUMBER)
-- Business Question: Which 5 product categories lead in revenue and which 5 trail?
-- Explanation: Uses window functions RANK() and ROW_NUMBER() in both ascending and descending order.
-- Expected Output Columns: product_category, total_gross_sales, top_rank, bottom_rank, performance_tier
-- ----------------------------------------------------------------------------
WITH cat_sales AS (
    SELECT
        p.product_category,
        ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
        RANK() OVER (ORDER BY SUM(f.sales_amount) DESC)       AS top_rank,
        ROW_NUMBER() OVER (ORDER BY SUM(f.sales_amount) ASC)  AS bottom_rank
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.product_category
)
SELECT
    product_category,
    total_gross_sales,
    top_rank,
    bottom_rank,
    CASE
        WHEN top_rank <= 5 THEN 'Top 5'
        ELSE 'Bottom 5'
    END AS performance_tier
FROM cat_sales
WHERE top_rank <= 5 OR bottom_rank <= 5
ORDER BY total_gross_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 6: Regional Distribution Filtered by Minimum Volume (GROUP BY + HAVING)
-- Business Question: Which geographic region groups exceed 6,000 orders and how do they share revenue?
-- Explanation: Demonstrates GROUP BY with HAVING filter across DIM_REGION.
-- Expected Output Columns: region_group, distinct_localities, total_orders, total_gross_sales, avg_order_value
-- ----------------------------------------------------------------------------
SELECT
    r.region_group,
    COUNT(DISTINCT r.region_id)   AS distinct_localities,
    COUNT(DISTINCT f.sales_id)    AS total_orders,
    ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
    ROUND(AVG(f.sales_amount), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
GROUP BY r.region_group
HAVING COUNT(DISTINCT f.sales_id) > 6000
ORDER BY total_gross_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 7: Staging vs Fact Exception and Quarantine Audit (LEFT JOIN)
-- Business Question: How many staged raw records were excluded vs promoted to FACT_SALES?
-- Explanation: Uses LEFT JOIN from STG_SALES_RAW to FACT_SALES to identify quarantined null rows.
-- Expected Output Columns: record_status, row_count, raw_sales_sum
-- ----------------------------------------------------------------------------
SELECT
    CASE
        WHEN f.sales_id IS NOT NULL THEN 'Promoted to FACT_SALES'
        ELSE 'Quarantined (Incomplete Null Row)'
    END AS record_status,
    COUNT(*) AS row_count,
    ROUND(NVL(SUM(s.sales_amount), 0), 2) AS raw_sales_sum
FROM stg_sales_raw s
LEFT JOIN fact_sales f ON s.sales_id = f.sales_id
GROUP BY CASE WHEN f.sales_id IS NOT NULL THEN 'Promoted to FACT_SALES' ELSE 'Quarantined (Incomplete Null Row)' END;

-- ----------------------------------------------------------------------------
-- Query 8: Order Ticket-Size Tiering by Customer Gender (CASE WHEN)
-- Business Question: How do Low (<$300), Medium ($300-$700), and High (>$700) orders distribute by gender?
-- Explanation: Classifies each transaction into revenue tiers and computes segment totals.
-- Expected Output Columns: customer_gender, ticket_tier, order_count, total_gross_sales
-- ----------------------------------------------------------------------------
SELECT
    s.customer_gender,
    CASE
        WHEN f.sales_amount < 300 THEN 'Low (<$300)'
        WHEN f.sales_amount <= 700 THEN 'Medium ($300-$700)'
        ELSE 'High (>$700)'
    END AS ticket_tier,
    COUNT(DISTINCT f.sales_id)    AS order_count,
    ROUND(SUM(f.sales_amount), 2) AS total_gross_sales
FROM fact_sales f
JOIN dim_customer_segment s ON f.segment_id = s.segment_id
GROUP BY
    s.customer_gender,
    CASE
        WHEN f.sales_amount < 300 THEN 'Low (<$300)'
        WHEN f.sales_amount <= 700 THEN 'Medium ($300-$700)'
        ELSE 'High (>$700)'
    END
ORDER BY s.customer_gender, ticket_tier;

-- ----------------------------------------------------------------------------
-- Query 9: Pareto Concentration Analysis — Top 20% of Categories Share of Revenue (CTE)
-- Business Question: What percentage of total revenue is generated by the top 20% (top 5) categories?
-- Explanation: Uses a multi-step CTE with NTILE(5) / ROW_NUMBER() to measure revenue concentration.
-- Expected Output Columns: top_20_pct_categories, top_20_pct_sales, overall_sales, concentration_share_pct
-- ----------------------------------------------------------------------------
WITH cat_totals AS (
    SELECT
        p.product_category,
        SUM(f.sales_amount) AS cat_sales,
        ROW_NUMBER() OVER (ORDER BY SUM(f.sales_amount) DESC) AS rn,
        COUNT(*) OVER () AS total_cats
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.product_category
)
SELECT
    COUNT(CASE WHEN rn <= CEIL(total_cats * 0.20) THEN 1 END) AS top_20_pct_categories,
    ROUND(SUM(CASE WHEN rn <= CEIL(total_cats * 0.20) THEN cat_sales ELSE 0 END), 2) AS top_20_pct_sales,
    ROUND(SUM(cat_sales), 2) AS overall_sales,
    ROUND(
        SUM(CASE WHEN rn <= CEIL(total_cats * 0.20) THEN cat_sales ELSE 0 END)
        / NULLIF(SUM(cat_sales), 0) * 100,
        2
    ) AS concentration_share_pct
FROM cat_totals;

-- ----------------------------------------------------------------------------
-- Query 10: Month-over-Month Revenue Growth Using LAG()
-- Business Question: What is the Month-over-Month percentage sales growth across 2024?
-- Explanation: Uses CTE + LAG() window function ordered chronologically by year and month.
-- Expected Output Columns: year_month, monthly_sales, prior_month_sales, mom_growth_pct
-- ----------------------------------------------------------------------------
WITH monthly_rev AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        ROUND(SUM(f.sales_amount), 2) AS monthly_sales
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_month,
    monthly_sales,
    LAG(monthly_sales) OVER (ORDER BY year_num, month_num) AS prior_month_sales,
    ROUND(
        (monthly_sales - LAG(monthly_sales) OVER (ORDER BY year_num, month_num))
        / NULLIF(LAG(monthly_sales) OVER (ORDER BY year_num, month_num), 0) * 100,
        2
    ) AS mom_growth_pct
FROM monthly_rev
ORDER BY year_num, month_num;

-- ----------------------------------------------------------------------------
-- Query 11: Above-Average Product Categories Using a Subquery
-- Business Question: Which product categories outperform the overall average category revenue?
-- Explanation: Compares each category's total sales against a scalar subquery computing mean category sales.
-- Expected Output Columns: product_category, category_sales, overall_avg_category_sales, variance_above_avg
-- ----------------------------------------------------------------------------
SELECT
    p.product_category,
    ROUND(SUM(f.sales_amount), 2) AS category_sales,
    (
        SELECT ROUND(AVG(cat_rev), 2)
        FROM (
            SELECT SUM(sales_amount) AS cat_rev
            FROM fact_sales
            GROUP BY product_id
        )
    ) AS overall_avg_category_sales,
    ROUND(
        SUM(f.sales_amount) - (
            SELECT AVG(cat_rev)
            FROM (
                SELECT SUM(sales_amount) AS cat_rev
                FROM fact_sales
                GROUP BY product_id
            )
        ),
        2
    ) AS variance_above_avg
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_category
HAVING SUM(f.sales_amount) > (
    SELECT AVG(cat_rev)
    FROM (
        SELECT SUM(sales_amount) AS cat_rev
        FROM fact_sales
        GROUP BY product_id
    )
)
ORDER BY category_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 12: Quarterly Cohort and Weekday vs Weekend Performance
-- Business Question: How do sales and average order values differ between weekdays and weekends across quarters?
-- Explanation: Groups transactions by quarter_num and is_weekend indicator from DIM_DATE.
-- Expected Output Columns: quarter_num, day_type, order_count, gross_sales, avg_order_value
-- ----------------------------------------------------------------------------
SELECT
    d.quarter_num,
    CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(DISTINCT f.sales_id)    AS order_count,
    ROUND(SUM(f.sales_amount), 2) AS gross_sales,
    ROUND(AVG(f.sales_amount), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.quarter_num, CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END
ORDER BY d.quarter_num, day_type;
