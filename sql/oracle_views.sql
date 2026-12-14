-- ============================================================================
-- oracle_views.sql: Reusable Analytical Views (Oracle SQL)
-- ============================================================================

-- 1. Executive KPI Summary View
CREATE OR REPLACE VIEW v_sales_kpi_summary AS
SELECT
    COUNT(DISTINCT f.sales_id) AS total_valid_orders,
    SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
    SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0) * 100, 2
    ) AS completed_rate_pct,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.order_status IN ('Completed', 'Returned') THEN 1 ELSE 0 END), 0) * 100, 2
    ) AS return_rate_pct,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END), 2) AS total_gross_sales,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.discount_amount ELSE 0 END), 2) AS total_discount,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS total_net_sales,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END), 0), 2
    ) AS avg_order_value,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Completed' THEN f.discount_amount ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END), 0) * 100, 2
    ) AS avg_discount_rate_pct,
    ROUND(AVG(CASE WHEN f.order_status IN ('Completed', 'Returned') THEN f.fulfillment_days END), 2) AS avg_fulfillment_days
FROM fact_sales f;

-- 2. Monthly Sales Trend (24 Months) with Cumulative Total and MoM Growth
CREATE OR REPLACE VIEW v_monthly_sales_trend AS
WITH monthly AS (
    SELECT
        d.year_num,
        d.month_num,
        d.month_name,
        d.year_month,
        COUNT(DISTINCT f.sales_id) AS total_orders,
        SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
        ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END), 2) AS monthly_gross_sales,
        ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS monthly_net_sales
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.month_name, d.year_month
)
SELECT
    year_num,
    month_num,
    month_name,
    year_month,
    total_orders,
    completed_orders,
    monthly_gross_sales,
    monthly_net_sales,
    SUM(monthly_net_sales) OVER (ORDER BY year_num, month_num) AS cumulative_net_sales,
    LAG(monthly_net_sales) OVER (ORDER BY year_num, month_num) AS prior_month_net_sales,
    ROUND(
        (monthly_net_sales - LAG(monthly_net_sales) OVER (ORDER BY year_num, month_num))
        / NULLIF(LAG(monthly_net_sales) OVER (ORDER BY year_num, month_num), 0) * 100, 2
    ) AS mom_net_growth_pct
FROM monthly
ORDER BY year_num, month_num;

-- 3. Category Performance and Return Rates
CREATE OR REPLACE VIEW v_category_performance AS
SELECT
    p.product_category,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
    SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.order_status IN ('Completed', 'Returned') THEN 1 ELSE 0 END), 0) * 100, 2
    ) AS return_rate_pct,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS total_net_sales,
    RANK() OVER (ORDER BY SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END) DESC) AS sales_rank
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_category
ORDER BY total_net_sales DESC;

-- 4. Regional and Channel Performance
CREATE OR REPLACE VIEW v_regional_channel_sales AS
SELECT
    r.region_name,
    r.sales_channel,
    COUNT(*) AS total_orders,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS total_net_sales,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END), 0), 2
    ) AS avg_order_value
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
GROUP BY r.region_name, r.sales_channel
ORDER BY total_net_sales DESC;
