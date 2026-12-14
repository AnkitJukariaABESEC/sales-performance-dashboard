-- ============================================================================
-- oracle_views.sql: Reusable Analytical Views (Oracle SQL)
-- Note: Uses "and" instead of ampersand in comments to prevent SQL*Plus prompts.
-- ============================================================================

-- 1. Executive KPI Summary View
CREATE OR REPLACE VIEW v_sales_kpi_summary AS
SELECT
    COUNT(DISTINCT f.sales_id)                                               AS total_orders,
    ROUND(SUM(f.sales_amount), 2)                                            AS total_gross_sales,
    ROUND(SUM(f.discount_amount), 2)                                         AS total_discount,
    ROUND(SUM(f.net_sales), 2)                                               AS total_net_sales,
    ROUND(AVG(f.sales_amount), 2)                                            AS avg_order_value,
    ROUND(SUM(f.discount_amount) / NULLIF(SUM(f.sales_amount), 0) * 100, 2)  AS avg_discount_rate_pct,
    ROUND(SUM(f.net_sales) / NULLIF(SUM(f.sales_amount), 0) * 100, 2)        AS net_retention_pct,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT f.date_key), 0), 2)    AS daily_run_rate_sales
FROM fact_sales f;

-- 2. Monthly Sales Trend with Running Total and MoM Growth
CREATE OR REPLACE VIEW v_monthly_sales_trend AS
WITH monthly AS (
    SELECT
        d.year_num,
        d.month_num,
        d.month_name,
        d.year_month,
        COUNT(DISTINCT f.sales_id)    AS order_count,
        COUNT(DISTINCT f.date_key)    AS active_days,
        ROUND(SUM(f.sales_amount), 2) AS monthly_gross_sales,
        ROUND(SUM(f.net_sales), 2)    AS monthly_net_sales,
        ROUND(AVG(f.sales_amount), 2) AS avg_order_value
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.month_name, d.year_month
)
SELECT
    year_num,
    month_num,
    month_name,
    year_month,
    order_count,
    active_days,
    monthly_gross_sales,
    monthly_net_sales,
    avg_order_value,
    ROUND(monthly_gross_sales / NULLIF(active_days, 0), 2) AS daily_run_rate,
    SUM(monthly_gross_sales) OVER (ORDER BY year_num, month_num) AS cumulative_gross_sales,
    LAG(monthly_gross_sales) OVER (ORDER BY year_num, month_num) AS prior_month_sales,
    ROUND(
        (monthly_gross_sales - LAG(monthly_gross_sales) OVER (ORDER BY year_num, month_num))
        / NULLIF(LAG(monthly_gross_sales) OVER (ORDER BY year_num, month_num), 0) * 100,
        2
    ) AS mom_growth_pct
FROM monthly
ORDER BY year_num, month_num;

-- 3. Top 10 Product Categories with Window Ranking
CREATE OR REPLACE VIEW v_top_10_products AS
WITH prod_agg AS (
    SELECT
        p.product_id,
        p.product_category,
        COUNT(DISTINCT f.sales_id)       AS order_count,
        ROUND(SUM(f.sales_amount), 2)    AS total_gross_sales,
        ROUND(SUM(f.discount_amount), 2) AS total_discount,
        ROUND(SUM(f.net_sales), 2)       AS total_net_sales,
        ROUND(AVG(f.sales_amount), 2)    AS avg_order_value
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.product_id, p.product_category
),
ranked AS (
    SELECT
        RANK() OVER (ORDER BY total_gross_sales DESC)       AS sales_rank,
        DENSE_RANK() OVER (ORDER BY total_gross_sales DESC) AS sales_dense_rank,
        product_id,
        product_category,
        order_count,
        total_gross_sales,
        total_discount,
        total_net_sales,
        avg_order_value,
        ROUND(total_gross_sales / NULLIF(SUM(total_gross_sales) OVER (), 0) * 100, 2) AS revenue_share_pct
    FROM prod_agg
)
SELECT *
FROM ranked
WHERE sales_rank <= 10
ORDER BY sales_rank;

-- 4. Regional Sales Performance by Region Group
CREATE OR REPLACE VIEW v_regional_sales AS
SELECT
    r.region_group,
    COUNT(DISTINCT r.region_id)                                        AS distinct_localities,
    COUNT(DISTINCT f.sales_id)                                         AS total_orders,
    ROUND(SUM(f.sales_amount), 2)                                      AS total_gross_sales,
    ROUND(SUM(f.net_sales), 2)                                         AS total_net_sales,
    ROUND(AVG(f.sales_amount), 2)                                      AS avg_order_value,
    ROUND(SUM(f.sales_amount) / NULLIF(SUM(SUM(f.sales_amount)) OVER (), 0) * 100, 2) AS region_share_pct,
    RANK() OVER (ORDER BY SUM(f.sales_amount) DESC)                    AS region_rank
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
GROUP BY r.region_group
ORDER BY total_gross_sales DESC;

-- 5. Customer Demographic Performance (Gender and Age Band)
CREATE OR REPLACE VIEW v_demographic_sales AS
SELECT
    s.customer_gender,
    s.age_group,
    COUNT(DISTINCT f.sales_id)    AS order_count,
    ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
    ROUND(SUM(f.net_sales), 2)    AS total_net_sales,
    ROUND(AVG(f.sales_amount), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_customer_segment s ON f.segment_id = s.segment_id
GROUP BY s.customer_gender, s.age_group
ORDER BY total_gross_sales DESC;
