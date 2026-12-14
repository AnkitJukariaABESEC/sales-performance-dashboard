-- ============================================================================
-- oracle_load.sql: Oracle Post-Load Row Counts and Revenue Reconciliation
-- Load CSVs from data/clean/ into DIM_DATE, DIM_PRODUCT, DIM_REGION,
-- DIM_CUSTOMER_SEGMENT, DIM_SALES_REP, and FACT_SALES (in that order).
-- ============================================================================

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

-- Completed Net Sales reconciliation against expected clean benchmark ($4,800,282.70)
SELECT
    COUNT(*) AS total_valid_orders,
    SUM(CASE WHEN order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
    ROUND(SUM(CASE WHEN order_status = 'Completed' THEN net_sales ELSE 0 END), 2) AS oracle_completed_net_sales,
    4800282.70 AS expected_clean_net_sales,
    ROUND(
        ABS(SUM(CASE WHEN order_status = 'Completed' THEN net_sales ELSE 0 END) - 4800282.70)
        / 4800282.70 * 100,
        6
    ) AS variance_pct,
    CASE
        WHEN ABS(SUM(CASE WHEN order_status = 'Completed' THEN net_sales ELSE 0 END) - 4800282.70)
             / 4800282.70 * 100 <= 0.1
        THEN 'PASS (<= 0.1%)'
        ELSE 'FAIL (> 0.1%)'
    END AS reconciliation_status
FROM fact_sales;
