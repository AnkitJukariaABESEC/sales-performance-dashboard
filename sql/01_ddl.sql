-- ============================================================================
-- 01_ddl.sql: Oracle DDL for Sales Performance Dashboard Star Schema
-- Target: Oracle Database 19c / 21c / 23ai
-- ============================================================================

-- Drop existing objects safely if re-running
BEGIN
    FOR rec IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_SALES', 'DIM_DATE', 'DIM_PRODUCT',
            'DIM_REGION', 'DIM_CUSTOMER_SEGMENT', 'DIM_SALES_REP', 'STG_SALES_RAW'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || rec.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- Staging table for raw CSV inspection (optional audit trail)
CREATE TABLE stg_sales_raw (
    raw_row_num          NUMBER(10),
    sales_id             VARCHAR2(64),
    product_category     VARCHAR2(100),
    sales_amount         NUMBER(12, 2),
    discount_amount      NUMBER(12, 2),
    sales_region         VARCHAR2(150),
    date_of_sale         VARCHAR2(30),
    customer_age         NUMBER(5, 1),
    customer_gender      VARCHAR2(30),
    sales_representative VARCHAR2(150)
);

-- Dimension 1: Calendar Date
CREATE TABLE dim_date (
    date_key    NUMBER(8)    CONSTRAINT pk_dim_date PRIMARY KEY,
    full_date   DATE         NOT NULL,
    year_num    NUMBER(4)    NOT NULL,
    quarter_num NUMBER(1)    NOT NULL,
    month_num   NUMBER(2)    NOT NULL,
    month_name  VARCHAR2(10) NOT NULL,
    year_month  VARCHAR2(7)  NOT NULL,
    day_of_week VARCHAR2(15) NOT NULL,
    is_weekend  NUMBER(1)    DEFAULT 0 CHECK (is_weekend IN (0, 1))
);

-- Dimension 2: Product Category
CREATE TABLE dim_product (
    product_id       NUMBER(10)    CONSTRAINT pk_dim_product PRIMARY KEY,
    product_category VARCHAR2(100) NOT NULL CONSTRAINT uq_dim_product_cat UNIQUE
);

-- Dimension 3: Region (city-level sales_region + derived region_group)
CREATE TABLE dim_region (
    region_id    NUMBER(10)    CONSTRAINT pk_dim_region PRIMARY KEY,
    sales_region VARCHAR2(150) NOT NULL,
    region_group VARCHAR2(30)  NOT NULL,
    CONSTRAINT uq_dim_region UNIQUE (sales_region, region_group)
);

-- Dimension 4: Customer Segment (Gender + Age Band)
CREATE TABLE dim_customer_segment (
    segment_id      NUMBER(10)   CONSTRAINT pk_dim_segment PRIMARY KEY,
    customer_gender VARCHAR2(20) NOT NULL,
    age_group       VARCHAR2(20) NOT NULL,
    CONSTRAINT uq_dim_segment UNIQUE (customer_gender, age_group)
);

-- Dimension 5: Sales Representative
CREATE TABLE dim_sales_rep (
    rep_id               NUMBER(10)    CONSTRAINT pk_dim_rep PRIMARY KEY,
    sales_representative VARCHAR2(150) NOT NULL CONSTRAINT uq_dim_rep_name UNIQUE
);

-- Fact Table: Sales Transactions
CREATE TABLE fact_sales (
    sales_id        VARCHAR2(64)  CONSTRAINT pk_fact_sales PRIMARY KEY,
    date_key        NUMBER(8)     NOT NULL CONSTRAINT fk_sales_date    REFERENCES dim_date(date_key),
    product_id      NUMBER(10)    NOT NULL CONSTRAINT fk_sales_product REFERENCES dim_product(product_id),
    region_id       NUMBER(10)    NOT NULL CONSTRAINT fk_sales_region  REFERENCES dim_region(region_id),
    segment_id      NUMBER(10)    NOT NULL CONSTRAINT fk_sales_segment REFERENCES dim_customer_segment(segment_id),
    rep_id          NUMBER(10)    NOT NULL CONSTRAINT fk_sales_rep     REFERENCES dim_sales_rep(rep_id),
    sales_amount    NUMBER(12, 2) NOT NULL CHECK (sales_amount > 0),
    discount_amount NUMBER(12, 2) DEFAULT 0 NOT NULL CHECK (discount_amount >= 0),
    net_sales       NUMBER(12, 2) NOT NULL,
    customer_age    NUMBER(3)     CHECK (customer_age BETWEEN 18 AND 120)
);

-- Analytical Indexes on Foreign Keys
CREATE INDEX idx_fact_sales_date    ON fact_sales(date_key);
CREATE INDEX idx_fact_sales_product ON fact_sales(product_id);
CREATE INDEX idx_fact_sales_region  ON fact_sales(region_id);
CREATE INDEX idx_fact_sales_segment ON fact_sales(segment_id);
CREATE INDEX idx_fact_sales_rep     ON fact_sales(rep_id);
CREATE INDEX idx_dim_region_group   ON dim_region(region_group);
