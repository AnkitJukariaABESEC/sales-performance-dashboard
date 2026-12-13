# Star Schema & ER Diagram

## 1. Star Schema Diagram

```mermaid
erDiagram
    FACT_SALES {
        VARCHAR2 sales_id PK
        NUMBER date_key FK
        NUMBER product_id FK
        NUMBER region_id FK
        NUMBER segment_id FK
        NUMBER rep_id FK
        NUMBER sales_amount
        NUMBER discount_amount
        NUMBER net_sales
        NUMBER customer_age
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date
        NUMBER year_num
        NUMBER quarter_num
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month
        VARCHAR2 day_of_week
        NUMBER is_weekend
    }

    DIM_PRODUCT {
        NUMBER product_id PK
        VARCHAR2 product_category
    }

    DIM_REGION {
        NUMBER region_id PK
        VARCHAR2 sales_region
        VARCHAR2 region_group
    }

    DIM_CUSTOMER_SEGMENT {
        NUMBER segment_id PK
        VARCHAR2 customer_gender
        VARCHAR2 age_group
    }

    DIM_SALES_REP {
        NUMBER rep_id PK
        VARCHAR2 sales_representative
    }

    DIM_DATE ||--o{ FACT_SALES : "date_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_id"
    DIM_REGION ||--o{ FACT_SALES : "region_id"
    DIM_CUSTOMER_SEGMENT ||--o{ FACT_SALES : "segment_id"
    DIM_SALES_REP ||--o{ FACT_SALES : "rep_id"
```

---

## 2. Table Dictionary

| Table | Type | Grain | Key Columns & Purpose |
|---|---|---|---|
| `FACT_SALES` | Fact | One row per valid transaction (`sales_id`) | Stores `sales_amount`, `discount_amount`, `net_sales`, `customer_age`, and foreign keys to all 5 dimensions. |
| `DIM_DATE` | Dimension | One calendar date (`YYYYMMDD`) | Enables Year -> Quarter -> Month -> Date drill-down and weekday/weekend analysis. |
| `DIM_PRODUCT` | Dimension | One product category | Normalized lookup of the 24 `product_category` values. |
| `DIM_REGION` | Dimension | One `sales_region` + `region_group` | Supports top-level slicing by `region_group` (`North`, `South`, `East`, `West`, `Lake`, `Port`, `New`, `Other`) and drill-down to city-level `sales_region`. |
| `DIM_CUSTOMER_SEGMENT` | Dimension | One `(customer_gender, age_group)` pair | Segments customers across Gender (`Male`, `Female`, `Other`) and Age Bands (`18-24`, `25-34`, `35-44`, `45-54`, `55+`). |
| `DIM_SALES_REP` | Dimension | One sales representative | Enables rep-level ranking and leaderboard queries. |
