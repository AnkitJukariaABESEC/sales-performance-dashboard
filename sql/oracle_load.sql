-- ============================================================================
-- oracle_load.sql: Oracle Data Loading and Post-Load Verification Script
-- Target: Oracle Database 19c / 21c / 23ai / 26ai
--
-- Recommended Bulk Load Methods (run in order: DIM_* first, FACT_SALES last):
--   Method A (Python batch insert): Run `python python/load_oracle.py`
--   Method B (SQL*Loader): Run `sqlldr userid=sales_bi/pwd@FREEPDB1 control=sql/02_load_sqlldr.ctl`
--   Method C (Oracle SQL Developer / FreeSQL): Import CSVs from data/clean/
-- ============================================================================

-- Verify row counts across all loaded Star Schema tables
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

-- Post-load revenue reconciliation check against raw CSV total ($49,515,372.53)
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
