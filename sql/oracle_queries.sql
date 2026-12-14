-- ============================================================================
-- oracle_queries.sql: 12 Analytical Queries for Synthetic Sales Dashboard
-- Target: Oracle SQL (19c / 21c / 23ai / 26ai)
-- Demonstrates: SELECT, WHERE, ORDER BY, GROUP BY, HAVING, JOIN, LEFT JOIN,
--   CASE WHEN, Aggregates, MEDIAN, Subqueries, CTEs, RANK, ROW_NUMBER, LAG
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Query 1: Volume and Net Revenue by Product Category
-- Business Question: How many orders and how much net revenue does each category generate?
-- Explanation: Joins FACT_SALES to DIM_PRODUCT and sums Completed gross and net sales.
-- Expected Output Columns: product_category, total_orders, completed_orders, total_gross_sales, total_net_sales
-- ----------------------------------------------------------------------------
SELECT
    p.product_category,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END), 2) AS total_gross_sales,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS total_net_sales
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_category
ORDER BY total_net_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 2: Average and Median Completed Order Value by Customer Segment
-- Business Question: How do mean and median basket values compare across Consumer, Corporate, and VIP Loyalty?
-- Explanation: Uses Oracle MEDIAN() and AVG() filtered to Completed orders.
-- Expected Output Columns: segment_name, completed_orders, avg_order_value, median_order_value
-- ----------------------------------------------------------------------------
SELECT
    s.segment_name,
    COUNT(*) AS completed_orders,
    ROUND(AVG(f.gross_sales), 2) AS avg_order_value,
    ROUND(MEDIAN(f.gross_sales), 2) AS median_order_value
FROM fact_sales f
JOIN dim_customer_segment s ON f.segment_id = s.segment_id
WHERE f.order_status = 'Completed'
GROUP BY s.segment_name
ORDER BY avg_order_value DESC;

-- ----------------------------------------------------------------------------
-- Query 3: Return Rate and Discount Rate by Product Category (CASE WHEN)
-- Business Question: Which categories have the highest return rates and promotional discount intensity?
-- Explanation: Uses conditional aggregation (CASE WHEN) with NULLIF zero-division guards.
-- Expected Output Columns: product_category, fulfilled_orders, returned_orders, return_rate_pct, discount_rate_pct
-- ----------------------------------------------------------------------------
SELECT
    p.product_category,
    SUM(CASE WHEN f.order_status IN ('Completed', 'Returned') THEN 1 ELSE 0 END) AS fulfilled_orders,
    SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.order_status IN ('Completed', 'Returned') THEN 1 ELSE 0 END), 0) * 100, 2
    ) AS return_rate_pct,
    ROUND(
        SUM(CASE WHEN f.order_status = 'Completed' THEN f.discount_amount ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END), 0) * 100, 2
    ) AS discount_rate_pct
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_category
ORDER BY return_rate_pct DESC;

-- ----------------------------------------------------------------------------
-- Query 4: 24-Month Monthly and Quarterly Sales Trend
-- Business Question: How do order volume and realized net sales evolve across all 24 months (2024-2025)?
-- Explanation: Joins FACT_SALES to role-playing DIM_DATE via order_date_key.
-- Expected Output Columns: year_num, quarter_num, year_month, total_orders, completed_net_sales
-- ----------------------------------------------------------------------------
SELECT
    d.year_num,
    d.quarter_num,
    d.year_month,
    COUNT(*) AS total_orders,
    ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS completed_net_sales
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.year_num, d.quarter_num, d.year_month
ORDER BY d.year_num, d.year_month;

-- ----------------------------------------------------------------------------
-- Query 5: Top 5 and Bottom 5 Products Overall (RANK and ROW_NUMBER)
-- Business Question: Which 5 product SKUs generate the most Net Sales and which 5 generate the least?
-- Explanation: Ranks all 40 products using RANK() and ROW_NUMBER() in a CTE.
-- Expected Output Columns: product_name, product_category, total_net_sales, top_rank, bottom_rank, tier
-- ----------------------------------------------------------------------------
WITH prod_sales AS (
    SELECT
        p.product_name,
        p.product_category,
        ROUND(SUM(f.net_sales), 2) AS total_net_sales,
        RANK() OVER (ORDER BY SUM(f.net_sales) DESC) AS top_rank,
        ROW_NUMBER() OVER (ORDER BY SUM(f.net_sales) ASC) AS bottom_rank
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    WHERE f.order_status = 'Completed'
    GROUP BY p.product_name, p.product_category
)
SELECT
    product_name,
    product_category,
    total_net_sales,
    top_rank,
    bottom_rank,
    CASE WHEN top_rank <= 5 THEN 'Top 5' ELSE 'Bottom 5' END AS tier
FROM prod_sales
WHERE top_rank <= 5 OR bottom_rank <= 5
ORDER BY total_net_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 6: Regional and Channel Distribution (GROUP BY + HAVING)
-- Business Question: Which region-channel pairs exceed 600 completed orders?
-- Explanation: Filters aggregated regional channels using HAVING.
-- Expected Output Columns: region_name, sales_channel, completed_orders, total_net_sales, avg_order_value
-- ----------------------------------------------------------------------------
SELECT
    r.region_name,
    r.sales_channel,
    COUNT(*) AS completed_orders,
    ROUND(SUM(f.net_sales), 2) AS total_net_sales,
    ROUND(AVG(f.gross_sales), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
WHERE f.order_status = 'Completed'
GROUP BY r.region_name, r.sales_channel
HAVING COUNT(*) > 600
ORDER BY total_net_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 7: Order Lifecycle Status and Ship-Date Exception Audit (LEFT JOIN)
-- Business Question: How do order counts and missing ship dates distribute across statuses?
-- Explanation: Uses LEFT JOIN from FACT_SALES to role-playing DIM_DATE (ship_date_key).
-- Expected Output Columns: order_status, order_count, missing_ship_dates, avg_fulfillment_days
-- ----------------------------------------------------------------------------
SELECT
    f.order_status,
    COUNT(*) AS order_count,
    SUM(CASE WHEN sd.date_key IS NULL THEN 1 ELSE 0 END) AS missing_ship_dates,
    ROUND(AVG(f.fulfillment_days), 2) AS avg_fulfillment_days
FROM fact_sales f
LEFT JOIN dim_date sd ON f.ship_date_key = sd.date_key
GROUP BY f.order_status
ORDER BY order_count DESC;

-- ----------------------------------------------------------------------------
-- Query 8: Fulfillment Speed and Sales by Rep Seniority Tier
-- Business Question: Do Senior reps achieve faster fulfillment and larger AOV than Associates?
-- Explanation: Joins FACT_SALES to DIM_SALES_REP to compare rep tiers.
-- Expected Output Columns: rep_tier, completed_orders, total_net_sales, avg_order_value, avg_fulfillment_days
-- ----------------------------------------------------------------------------
SELECT
    sr.rep_tier,
    COUNT(*) AS completed_orders,
    ROUND(SUM(f.net_sales), 2) AS total_net_sales,
    ROUND(AVG(f.gross_sales), 2) AS avg_order_value,
    ROUND(AVG(f.fulfillment_days), 2) AS avg_fulfillment_days
FROM fact_sales f
JOIN dim_sales_rep sr ON f.rep_id = sr.rep_id
WHERE f.order_status = 'Completed'
GROUP BY sr.rep_tier
ORDER BY total_net_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 9: Pareto Concentration — Share of Net Sales from Top 20% of Products (CTE)
-- Business Question: What percentage of total net revenue comes from the top 20% (8 of 40) products?
-- Explanation: Uses a CTE with ROW_NUMBER() and COUNT() OVER () to calculate concentration share.
-- Expected Output Columns: top_20_pct_products, top_20_pct_net_sales, overall_net_sales, concentration_share_pct
-- ----------------------------------------------------------------------------
WITH prod_totals AS (
    SELECT
        p.product_id,
        SUM(f.net_sales) AS prod_net_sales,
        ROW_NUMBER() OVER (ORDER BY SUM(f.net_sales) DESC) AS rn,
        COUNT(*) OVER () AS total_prods
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    WHERE f.order_status = 'Completed'
    GROUP BY p.product_id
)
SELECT
    COUNT(CASE WHEN rn <= CEIL(total_prods * 0.20) THEN 1 END) AS top_20_pct_products,
    ROUND(SUM(CASE WHEN rn <= CEIL(total_prods * 0.20) THEN prod_net_sales ELSE 0 END), 2) AS top_20_pct_net_sales,
    ROUND(SUM(prod_net_sales), 2) AS overall_net_sales,
    ROUND(
        SUM(CASE WHEN rn <= CEIL(total_prods * 0.20) THEN prod_net_sales ELSE 0 END)
        / NULLIF(SUM(prod_net_sales), 0) * 100, 2
    ) AS concentration_share_pct
FROM prod_totals;

-- ----------------------------------------------------------------------------
-- Query 10: Month-over-Month Net Sales Growth Across 24 Months Using LAG()
-- Business Question: How much did Completed Net Sales grow or contract each month?
-- Explanation: Computes chronological monthly totals in a CTE and compares prior month via LAG().
-- Expected Output Columns: year_month, monthly_net_sales, prior_month_net_sales, mom_growth_pct
-- ----------------------------------------------------------------------------
WITH monthly_net AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        ROUND(SUM(f.net_sales), 2) AS monthly_net_sales
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    WHERE f.order_status = 'Completed'
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_month,
    monthly_net_sales,
    LAG(monthly_net_sales) OVER (ORDER BY year_num, month_num) AS prior_month_net_sales,
    ROUND(
        (monthly_net_sales - LAG(monthly_net_sales) OVER (ORDER BY year_num, month_num))
        / NULLIF(LAG(monthly_net_sales) OVER (ORDER BY year_num, month_num), 0) * 100, 2
    ) AS mom_growth_pct
FROM monthly_net
ORDER BY year_num, month_num;

-- ----------------------------------------------------------------------------
-- Query 11: Above-Average Product Categories Using a Subquery
-- Business Question: Which product categories exceed the average category Net Sales?
-- Explanation: Filters categories whose net revenue surpasses a scalar subquery mean.
-- Expected Output Columns: product_category, category_net_sales, avg_category_net_sales
-- ----------------------------------------------------------------------------
SELECT
    p.product_category,
    ROUND(SUM(f.net_sales), 2) AS category_net_sales,
    (
        SELECT ROUND(AVG(cat_net), 2)
        FROM (
            SELECT SUM(f2.net_sales) AS cat_net
            FROM fact_sales f2
            JOIN dim_product p2 ON f2.product_id = p2.product_id
            WHERE f2.order_status = 'Completed'
            GROUP BY p2.product_category
        )
    ) AS avg_category_net_sales
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
WHERE f.order_status = 'Completed'
GROUP BY p.product_category
HAVING SUM(f.net_sales) > (
    SELECT AVG(cat_net)
    FROM (
        SELECT SUM(f2.net_sales) AS cat_net
        FROM fact_sales f2
        JOIN dim_product p2 ON f2.product_id = p2.product_id
        WHERE f2.order_status = 'Completed'
        GROUP BY p2.product_category
    )
)
ORDER BY category_net_sales DESC;

-- ----------------------------------------------------------------------------
-- Query 12: Promotional vs Non-Promotional Cohort Comparison by Year and Quarter
-- Business Question: How do promotional discounts affect order value across 2024-2025 quarters?
-- Explanation: Groups Completed orders by year, quarter, and standardized is_promo_applied flag.
-- Expected Output Columns: year_num, quarter_num, promo_status, completed_orders, net_sales, avg_order_value
-- ----------------------------------------------------------------------------
SELECT
    d.year_num,
    d.quarter_num,
    CASE WHEN f.is_promo_applied = 1 THEN 'Promo Applied' ELSE 'Full Price' END AS promo_status,
    COUNT(*) AS completed_orders,
    ROUND(SUM(f.net_sales), 2) AS net_sales,
    ROUND(AVG(f.gross_sales), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
WHERE f.order_status = 'Completed'
GROUP BY d.year_num, d.quarter_num, CASE WHEN f.is_promo_applied = 1 THEN 'Promo Applied' ELSE 'Full Price' END
ORDER BY d.year_num, d.quarter_num, promo_status;
