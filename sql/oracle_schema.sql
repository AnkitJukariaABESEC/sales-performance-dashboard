-- ============================================================================
-- oracle_schema.sql: Oracle DDL for Synthetic Sales Performance Star Schema
-- Target: Oracle Database 19c / 21c / 23ai / 26ai FreeSQL
-- ============================================================================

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

CREATE TABLE stg_sales_raw (
    sales_id         VARCHAR2(64),
    order_date       VARCHAR2(30),
    ship_date        VARCHAR2(30),
    product_id       NUMBER(10),
    product_category VARCHAR2(60),
    region_id        NUMBER(10),
    sales_channel    VARCHAR2(40),
    segment_id       NUMBER(10),
    customer_gender  VARCHAR2(30),
    customer_age     NUMBER(5, 1),
    rep_id           NUMBER(10),
    quantity         NUMBER(6),
    unit_price       NUMBER(10, 2),
    gross_sales      NUMBER(12, 2),
    discount_amount  NUMBER(12, 2),
    net_sales        NUMBER(12, 2),
    is_promo_applied VARCHAR2(10),
    order_status     VARCHAR2(20)
);

CREATE TABLE dim_date (
    date_key    NUMBER(8)    CONSTRAINT pk_dim_date PRIMARY KEY,
    full_date   DATE         NOT NULL,
    year_num    NUMBER(4)    NOT NULL,
    quarter_num NUMBER(1)    NOT NULL CONSTRAINT chk_dim_date_qtr CHECK (quarter_num BETWEEN 1 AND 4),
    month_num   NUMBER(2)    NOT NULL CONSTRAINT chk_dim_date_mon CHECK (month_num BETWEEN 1 AND 12),
    month_name  VARCHAR2(10) NOT NULL,
    year_month  VARCHAR2(7)  NOT NULL,
    day_of_week VARCHAR2(15) NOT NULL,
    is_weekend  NUMBER(1)    DEFAULT 0 CONSTRAINT chk_dim_date_wknd CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_product (
    product_id       NUMBER(10)    CONSTRAINT pk_dim_product PRIMARY KEY,
    product_category VARCHAR2(60)  NOT NULL,
    sub_category     VARCHAR2(60)  NOT NULL,
    product_name     VARCHAR2(150) NOT NULL,
    base_unit_price  NUMBER(10, 2) NOT NULL CHECK (base_unit_price > 0),
    unit_cost        NUMBER(10, 2) NOT NULL CHECK (unit_cost > 0)
);

CREATE TABLE dim_region (
    region_id     NUMBER(10)   CONSTRAINT pk_dim_region PRIMARY KEY,
    region_name   VARCHAR2(40) NOT NULL,
    state_or_city VARCHAR2(80) NOT NULL,
    sales_channel VARCHAR2(40) NOT NULL
);

CREATE TABLE dim_customer_segment (
    segment_id      NUMBER(10)   CONSTRAINT pk_dim_segment PRIMARY KEY,
    segment_name    VARCHAR2(30) NOT NULL,
    customer_gender VARCHAR2(20) NOT NULL,
    age_group       VARCHAR2(20) NOT NULL
);

CREATE TABLE dim_sales_rep (
    rep_id               NUMBER(10)    CONSTRAINT pk_dim_rep PRIMARY KEY,
    sales_representative VARCHAR2(100) NOT NULL,
    rep_tier             VARCHAR2(20)  NOT NULL
);

CREATE TABLE fact_sales (
    sales_id         VARCHAR2(64)  CONSTRAINT pk_fact_sales PRIMARY KEY,
    order_date_key   NUMBER(8)     NOT NULL CONSTRAINT fk_sales_order_date REFERENCES dim_date(date_key),
    ship_date_key    NUMBER(8)     CONSTRAINT fk_sales_ship_date REFERENCES dim_date(date_key),
    product_id       NUMBER(10)    NOT NULL CONSTRAINT fk_sales_product REFERENCES dim_product(product_id),
    region_id        NUMBER(10)    NOT NULL CONSTRAINT fk_sales_region  REFERENCES dim_region(region_id),
    segment_id       NUMBER(10)    NOT NULL CONSTRAINT fk_sales_segment REFERENCES dim_customer_segment(segment_id),
    rep_id           NUMBER(10)    NOT NULL CONSTRAINT fk_sales_rep     REFERENCES dim_sales_rep(rep_id),
    quantity         NUMBER(6)     NOT NULL CONSTRAINT chk_qty_pos CHECK (quantity >= 1),
    unit_price       NUMBER(10, 2) NOT NULL CONSTRAINT chk_price_pos CHECK (unit_price > 0),
    gross_sales      NUMBER(12, 2) CONSTRAINT chk_gross_pos CHECK (gross_sales IS NULL OR gross_sales > 0),
    discount_amount  NUMBER(12, 2) CONSTRAINT chk_disc_nonneg CHECK (discount_amount IS NULL OR discount_amount >= 0),
    net_sales        NUMBER(12, 2) CONSTRAINT chk_net_nonneg CHECK (net_sales IS NULL OR net_sales >= 0),
    fulfillment_days NUMBER(4)     CONSTRAINT chk_fulfill_nonneg CHECK (fulfillment_days IS NULL OR fulfillment_days >= 0),
    is_promo_applied NUMBER(1)     NOT NULL CONSTRAINT chk_promo_flag CHECK (is_promo_applied IN (0, 1)),
    order_status     VARCHAR2(20)  NOT NULL CONSTRAINT chk_order_status CHECK (order_status IN ('Completed', 'Returned', 'Pending', 'Cancelled'))
);

CREATE INDEX idx_fact_order_date ON fact_sales(order_date_key);
CREATE INDEX idx_fact_ship_date  ON fact_sales(ship_date_key);
CREATE INDEX idx_fact_product    ON fact_sales(product_id);
CREATE INDEX idx_fact_region     ON fact_sales(region_id);
CREATE INDEX idx_fact_segment    ON fact_sales(segment_id);
CREATE INDEX idx_fact_rep        ON fact_sales(rep_id);
CREATE INDEX idx_fact_status     ON fact_sales(order_status);
