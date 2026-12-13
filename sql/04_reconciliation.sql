-- ============================================================================
-- 04_reconciliation.sql: Oracle SQL Reconciliation and Data Integrity Checks
-- ============================================================================

-- 1. Row counts across Star Schema tables
SELECT 'DIM_DATE' AS table_name, COUNT(*) AS row_count FROM dim_date
UNION ALL
SELECT 'DIM_PRODUCT', COUNT(*) FROM dim_product
UNION ALL
SELECT 'DIM_REGION', COUNT(*) FROM dim_region
UNION ALL
SELECT 'DIM_CUSTOMER_SEGMENT', COUNT(*) FROM dim_customer_segment
UNION ALL
SELECT 'DIM_SALES_REP', COUNT(*) FROM dim_sales_rep
UNION ALL
SELECT 'FACT_SALES', COUNT(*) FROM fact_sales;

-- 2. Revenue reconciliation against expected raw CSV total ($49,515,372.53)
SELECT
    COUNT(*) AS oracle_fact_rows,
    ROUND(SUM(sales_amount), 2) AS oracle_total_sales,
    49515372.53 AS source_csv_total_sales,
    ROUND(ABS(SUM(sales_amount) - 49515372.53) / 49515372.53 * 100, 6) AS variance_pct,
    CASE
        WHEN ABS(SUM(sales_amount) - 49515372.53) / 49515372.53 * 100 <= 0.1
        THEN 'PASS (<= 0.1%)'
        ELSE 'FAIL (> 0.1%)'
    END AS reconciliation_status
FROM fact_sales;

-- 3. Integrity checks (nulls, duplicates, negative amounts)
SELECT
    SUM(CASE WHEN sales_amount IS NULL OR sales_amount <= 0 THEN 1 ELSE 0 END) AS invalid_sales_rows,
    SUM(CASE WHEN discount_amount < 0 OR discount_amount > sales_amount THEN 1 ELSE 0 END) AS invalid_discount_rows,
    COUNT(*) - COUNT(DISTINCT sales_id) AS duplicate_sales_ids
FROM fact_sales;

-- 4. Region slicer check (example filter for 'North')
SELECT
    r.region_group,
    COUNT(DISTINCT f.sales_id) AS north_orders,
    ROUND(SUM(f.sales_amount), 2) AS north_total_sales
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
WHERE r.region_group = 'North'
GROUP BY r.region_group;
