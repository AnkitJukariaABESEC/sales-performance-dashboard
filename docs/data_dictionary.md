# Data Dictionary — Synthetic Sales Performance Dashboard (2024–2025)

Complete schema reference for all raw, cleaned, and Star Schema tables (`docs/data_dictionary.csv` mirrors this table in CSV format).

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `raw_sales_orders.csv` | `sales_id` | String (UUID) | Unique order identifier (PK) | `efc35a5f-e48c-4803-9f6d-ef32a60e1367` | PK; NOT NULL; deduplicated keeping first |
| `raw_sales_orders.csv` | `order_date` | Date String | Order placement date | `2024-07-12` | NOT NULL; parsed to ISO `YYYY-MM-DD` |
| `raw_sales_orders.csv` | `ship_date` | Date String | Order shipment date | `2024-07-15` | Nullable for Pending/Cancelled; `>= order_date` |
| `raw_sales_orders.csv` | `product_id` | Integer | Foreign Key to `raw_products` | `1` | FK -> `raw_products(product_id)` |
| `raw_sales_orders.csv` | `product_category` | String | Product category label | `Electronics` | 1 of 8 canonical categories |
| `raw_sales_orders.csv` | `region_id` | Integer | Foreign Key to `raw_regions` | `1` | FK -> `raw_regions(region_id)` |
| `raw_sales_orders.csv` | `sales_channel` | String | Order channel | `Online Web` | `Online Web`/`Mobile App`/`Retail Store`/`Wholesale Partner` |
| `raw_sales_orders.csv` | `segment_id` | Integer | Foreign Key to `raw_customer_segments` | `1` | FK -> `raw_customer_segments(segment_id)` |
| `raw_sales_orders.csv` | `customer_gender` | String | Customer gender category | `Male` | `Male`/`Female`/`Other`/`Unknown` |
| `raw_sales_orders.csv` | `customer_age` | Float/Int | Customer age in years | `34` | Nullable; `18 <= age <= 120` when present |
| `raw_sales_orders.csv` | `rep_id` | Integer | Foreign Key to `raw_sales_reps` | `5` | FK -> `raw_sales_reps(rep_id)` |
| `raw_sales_orders.csv` | `quantity` | Integer | Units ordered | `2` | `>= 1` |
| `raw_sales_orders.csv` | `unit_price` | Float | Unit selling price (USD) | `179.99` | `> 0` |
| `raw_sales_orders.csv` | `gross_sales` | Float | Gross order total (`unit_price * quantity`) | `359.98` | Nullable for Cancelled; `> 0` for Completed/Returned |
| `raw_sales_orders.csv` | `discount_amount` | Float | Promotional discount (USD) | `36.00` | Nullable for Cancelled; `>= 0` and `<= gross_sales` |
| `raw_sales_orders.csv` | `net_sales` | Float | Realized net sales (`gross_sales - discount_amount`) | `323.98` | Nullable for Pending/Cancelled; `>= 0` |
| `raw_sales_orders.csv` | `is_promo_applied` | String/Bool | Promo indicator | `Y` | Standardized to Boolean `True`/`False` |
| `raw_sales_orders.csv` | `order_status` | String | Order lifecycle state | `Completed` | `Completed`/`Returned`/`Pending`/`Cancelled` |
| `FACT_SALES` | `sales_id` | VARCHAR2(64) | Primary key of order | `efc35a5f-e48c-4803-9f6d-ef32a60e1367` | PK; NOT NULL; UNIQUE |
| `FACT_SALES` | `order_date_key` | NUMBER(8) | Role-playing FK to `DIM_DATE` | `20240712` | FK -> `DIM_DATE(date_key)`; NOT NULL |
| `FACT_SALES` | `ship_date_key` | NUMBER(8) | Role-playing FK to `DIM_DATE` | `20240715` | FK -> `DIM_DATE(date_key)`; Nullable |
| `FACT_SALES` | `product_id` | NUMBER(10) | FK to `DIM_PRODUCT` | `1` | FK -> `DIM_PRODUCT(product_id)`; NOT NULL |
| `FACT_SALES` | `region_id` | NUMBER(10) | FK to `DIM_REGION` | `1` | FK -> `DIM_REGION(region_id)`; NOT NULL |
| `FACT_SALES` | `segment_id` | NUMBER(10) | FK to `DIM_CUSTOMER_SEGMENT` | `1` | FK -> `DIM_CUSTOMER_SEGMENT(segment_id)`; NOT NULL |
| `FACT_SALES` | `rep_id` | NUMBER(10) | FK to `DIM_SALES_REP` | `5` | FK -> `DIM_SALES_REP(rep_id)`; NOT NULL |
| `FACT_SALES` | `quantity` | NUMBER(6) | Units ordered | `2` | `CHECK (quantity >= 1)` |
| `FACT_SALES` | `unit_price` | NUMBER(10,2) | Unit selling price | `179.99` | `CHECK (unit_price > 0)` |
| `FACT_SALES` | `gross_sales` | NUMBER(12,2) | Gross order sales | `359.98` | Nullable (Cancelled); `CHECK (gross_sales > 0)` |
| `FACT_SALES` | `discount_amount` | NUMBER(12,2) | Discount applied | `36.00` | Nullable (Cancelled); `CHECK (discount_amount >= 0)` |
| `FACT_SALES` | `net_sales` | NUMBER(12,2) | Realized net sales | `323.98` | Nullable (Pending/Cancelled); `CHECK (net_sales >= 0)` |
| `FACT_SALES` | `fulfillment_days` | NUMBER(4) | Days from order to ship | `3` | Nullable; `>= 0` |
| `FACT_SALES` | `is_promo_applied` | NUMBER(1) | Standardized promo flag (`1`/`0`) | `1` | `CHECK (is_promo_applied IN (0, 1))` |
| `FACT_SALES` | `order_status` | VARCHAR2(20) | Order lifecycle state | `Completed` | `Completed`/`Returned`/`Pending`/`Cancelled` |
| `DIM_DATE` | `date_key` | NUMBER(8) | Surrogate date key (`YYYYMMDD`) | `20240712` | PK; NOT NULL |
| `DIM_DATE` | `full_date` | DATE | Calendar date | `2024-07-12` | NOT NULL |
| `DIM_DATE` | `year_num` | NUMBER(4) | Calendar year | `2024` | `2024` or `2025` |
| `DIM_DATE` | `quarter_num` | NUMBER(1) | Calendar quarter (`1–4`) | `3` | `BETWEEN 1 AND 4` |
| `DIM_DATE` | `month_num` | NUMBER(2) | Calendar month (`1–12`) | `7` | `BETWEEN 1 AND 12` |
| `DIM_DATE` | `month_name` | VARCHAR2(10) | Short month name | `Jul` | NOT NULL |
| `DIM_DATE` | `year_month` | VARCHAR2(7) | Year-Month string | `2024-07` | `YYYY-MM` |
| `DIM_DATE` | `day_of_week` | VARCHAR2(15) | Weekday name | `Friday` | NOT NULL |
| `DIM_DATE` | `is_weekend` | NUMBER(1) | Weekend indicator | `0` | `IN (0, 1)` |
| `DIM_PRODUCT` | `product_id` | NUMBER(10) | Surrogate product key | `1` | PK; NOT NULL |
| `DIM_PRODUCT` | `product_category` | VARCHAR2(60) | Canonical product category | `Electronics` | 1 of 8 categories |
| `DIM_PRODUCT` | `sub_category` | VARCHAR2(60) | Product sub-category | `Audio` | NOT NULL |
| `DIM_PRODUCT` | `product_name` | VARCHAR2(150) | Product SKU name | `Wireless Noise-Canceling Headphones` | NOT NULL |
| `DIM_PRODUCT` | `base_unit_price` | NUMBER(10,2) | Catalog list price | `179.99` | `> 0` |
| `DIM_PRODUCT` | `unit_cost` | NUMBER(10,2) | Unit COGS | `98.00` | `> 0` |
| `DIM_REGION` | `region_id` | NUMBER(10) | Surrogate region/channel key | `1` | PK; NOT NULL |
| `DIM_REGION` | `region_name` | VARCHAR2(40) | Geographic region | `North` | `North`/`South`/`East`/`West`/`Central` |
| `DIM_REGION` | `state_or_city` | VARCHAR2(80) | Market city | `New York` | NOT NULL |
| `DIM_REGION` | `sales_channel` | VARCHAR2(40) | Sales channel | `Online Web` | 1 of 4 channels |
| `DIM_CUSTOMER_SEGMENT` | `segment_id` | NUMBER(10) | Surrogate segment key | `1` | PK; NOT NULL |
| `DIM_CUSTOMER_SEGMENT` | `segment_name` | VARCHAR2(30) | Customer tier | `Consumer` | `Consumer`/`Corporate`/`VIP Loyalty` |
| `DIM_CUSTOMER_SEGMENT` | `customer_gender` | VARCHAR2(20) | Customer gender | `Male` | `Male`/`Female`/`Other` |
| `DIM_CUSTOMER_SEGMENT` | `age_group` | VARCHAR2(20) | Age bracket | `25-34` | `18-24`/`25-34`/`35-44`/`45-54`/`55+` |
| `DIM_SALES_REP` | `rep_id` | NUMBER(10) | Surrogate rep key | `5` | PK; NOT NULL |
| `DIM_SALES_REP` | `sales_representative` | VARCHAR2(100) | Sales rep name | `Liam Brooks` | NOT NULL |
| `DIM_SALES_REP` | `rep_tier` | VARCHAR2(20) | Seniority tier | `Senior` | `Senior`/`Mid-Level`/`Associate` |
