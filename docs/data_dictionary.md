# Data Dictionary — Sales Performance Dashboard

Complete schema reference for all raw, cleaned, and Star Schema CSV tables (`docs/data_dictionary.csv` mirrors this table in machine-readable CSV format).

| Table Name | Column Name | Data Type | Description | Example Value | Validation Rule |
|---|---|---|---|---|---|
| `sales_100k.csv` (Raw) | `Unnamed: 0` | Integer | Raw pandas export row index | `0` | Dropped during cleaning (`0` to `99999`) |
| `sales_100k.csv` (Raw) | `Sales_ID` | String (UUID) | Unique transaction identifier (PK) | `efc35a5f-e48c-4803-9f6d-ef32a60e1367` | NOT NULL, UNIQUE |
| `sales_100k.csv` (Raw) | `Product_Category` | String | Retail product category | `Movies` | NOT NULL, 1 of 24 valid categories |
| `sales_100k.csv` (Raw) | `Sales_Amount` | Float | Gross transaction amount (USD) | `341.05` | Nullable in raw (10k nulls); > 0 in clean |
| `sales_100k.csv` (Raw) | `Discount` | Float | Currency discount applied (USD) | `45.98` | Nullable in raw; `>= 0` and `<= Sales_Amount` |
| `sales_100k.csv` (Raw) | `Sales_Region` | String | City/locality region name | `East Dianeport` | NOT NULL, non-empty string |
| `sales_100k.csv` (Raw) | `Date_of_Sale` | Date String | Order transaction date | `2024-07-12` | NOT NULL, `YYYY-MM-DD` format |
| `sales_100k.csv` (Raw) | `Customer_Age` | Float/Int | Customer age in years | `69.0` | Nullable in raw; `18 <= age <= 120` in clean |
| `sales_100k.csv` (Raw) | `Customer_Gender` | String | Customer gender category | `Male` | Nullable in raw; in `{Male, Female, Other, Unknown}` |
| `sales_100k.csv` (Raw) | `Sales_Representative` | String | Sales rep full name | `Bruce Rodriguez` | NOT NULL, non-empty string |
| `qa_injected_batch.csv` (Raw QA) | `Ship_Date` | Date String | Fulfillment ship date | `2024-07-15` | Nullable for Pending/Cancelled; `>= Date_of_Sale` |
| `qa_injected_batch.csv` (Raw QA) | `Is_Promo_Applied` | String/Bool | Mixed-format promo flag | `Y` | Standardized to Boolean `True`/`False` |
| `qa_injected_batch.csv` (Raw QA) | `Order_Status` | String | Order lifecycle state | `Completed` | In `{Completed, Pending, Cancelled}` |
| `FACT_SALES` | `sales_id` | VARCHAR2(64) | Primary Key of transaction | `efc35a5f-e48c-4803-9f6d-ef32a60e1367` | PK, NOT NULL, UNIQUE |
| `FACT_SALES` | `date_key` | NUMBER(8) | Foreign Key to `DIM_DATE` | `20240712` | FK -> `DIM_DATE(date_key)`, NOT NULL |
| `FACT_SALES` | `product_id` | NUMBER(10) | Foreign Key to `DIM_PRODUCT` | `15` | FK -> `DIM_PRODUCT(product_id)`, NOT NULL |
| `FACT_SALES` | `region_id` | NUMBER(10) | Foreign Key to `DIM_REGION` | `5120` | FK -> `DIM_REGION(region_id)`, NOT NULL |
| `FACT_SALES` | `segment_id` | NUMBER(10) | Foreign Key to `DIM_CUSTOMER_SEGMENT` | `10` | FK -> `DIM_CUSTOMER_SEGMENT(segment_id)`, NOT NULL |
| `FACT_SALES` | `rep_id` | NUMBER(10) | Foreign Key to `DIM_SALES_REP` | `8421` | FK -> `DIM_SALES_REP(rep_id)`, NOT NULL |
| `FACT_SALES` | `sales_amount` | NUMBER(12,2) | Validated gross revenue (USD) | `341.05` | NOT NULL, `CHECK (sales_amount > 0)` |
| `FACT_SALES` | `discount_amount` | NUMBER(12,2) | Validated discount amount (USD) | `45.98` | NOT NULL, `CHECK (discount_amount >= 0)` |
| `FACT_SALES` | `net_sales` | NUMBER(12,2) | Derived `sales_amount - discount_amount` | `295.07` | NOT NULL, `>= 0` |
| `FACT_SALES` | `customer_age` | NUMBER(3) | Customer age in integer years | `69` | `CHECK (customer_age BETWEEN 18 AND 120)` |
| `DIM_DATE` | `date_key` | NUMBER(8) | Surrogate date key (`YYYYMMDD`) | `20240712` | PK, NOT NULL |
| `DIM_DATE` | `full_date` | DATE | Calendar date | `2024-07-12` | NOT NULL |
| `DIM_DATE` | `year_num` | NUMBER(4) | Calendar year | `2024` | NOT NULL |
| `DIM_DATE` | `quarter_num` | NUMBER(1) | Calendar quarter (`1–4`) | `3` | `BETWEEN 1 AND 4` |
| `DIM_DATE` | `month_num` | NUMBER(2) | Month number (`1–12`) | `7` | `BETWEEN 1 AND 12` |
| `DIM_DATE` | `month_name` | VARCHAR2(10) | Short month name | `Jul` | NOT NULL |
| `DIM_DATE` | `year_month` | VARCHAR2(7) | Year-Month label | `2024-07` | Regex `^\d{4}-\d{2}$` |
| `DIM_DATE` | `day_of_week` | VARCHAR2(15) | Weekday name | `Friday` | NOT NULL |
| `DIM_DATE` | `is_weekend` | NUMBER(1) | Weekend indicator | `0` | `IN (0, 1)` |
| `DIM_PRODUCT` | `product_id` | NUMBER(10) | Surrogate product key | `15` | PK, NOT NULL |
| `DIM_PRODUCT` | `product_category` | VARCHAR2(100) | Canonical product category | `Movies` | NOT NULL, UNIQUE |
| `DIM_REGION` | `region_id` | NUMBER(10) | Surrogate region key | `5120` | PK, NOT NULL |
| `DIM_REGION` | `sales_region` | VARCHAR2(150) | Locality/city name | `East Dianeport` | NOT NULL |
| `DIM_REGION` | `region_group` | VARCHAR2(30) | Derived geographic prefix bucket | `East` | In `{North, South, East, West, Lake, Port, New, Other}` |
| `DIM_CUSTOMER_SEGMENT` | `segment_id` | NUMBER(10) | Surrogate segment key | `10` | PK, NOT NULL |
| `DIM_CUSTOMER_SEGMENT` | `customer_gender` | VARCHAR2(20) | Customer gender segment | `Male` | In `{Male, Female, Other, Unknown}` |
| `DIM_CUSTOMER_SEGMENT` | `age_group` | VARCHAR2(20) | Age bracket | `55+` | In `{18-24, 25-34, 35-44, 45-54, 55+, Unknown}` |
| `DIM_SALES_REP` | `rep_id` | NUMBER(10) | Surrogate rep key | `8421` | PK, NOT NULL |
| `DIM_SALES_REP` | `sales_representative` | VARCHAR2(150) | Representative full name | `Bruce Rodriguez` | NOT NULL, UNIQUE |
