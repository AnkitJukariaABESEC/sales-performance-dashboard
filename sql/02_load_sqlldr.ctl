-- ============================================================================
-- 02_load_sqlldr.ctl: SQL*Loader control file example for FACT_SALES
-- Run python/load_oracle.py to load all 5 dimensions + fact_sales in order,
-- or invoke sqlldr per CSV in data/star_schema/.
-- ============================================================================
OPTIONS (SKIP=1, DIRECT=TRUE, ERRORS=50)
LOAD DATA
INFILE '../data/star_schema/fact_sales.csv'
BADFILE 'fact_sales.bad'
DISCARDFILE 'fact_sales.dsc'
TRUNCATE INTO TABLE fact_sales
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    sales_id,
    date_key,
    product_id,
    region_id,
    segment_id,
    rep_id,
    sales_amount,
    discount_amount,
    net_sales,
    customer_age
)
