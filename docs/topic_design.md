# Topic Intake and Domain Design — Sales Performance Dashboard

**Project Topic:** Sales Performance Dashboard (`sales-performance-dashboard`)  
**Domain (Appendix A):** Retail and E-Commerce  
**Document Version:** 2.0 (Pure Synthetic Dataset Mode)

---

## 1. Organization Context & Data Source
* **Context:** **OmniRetail Commerce**, a multi-channel retail and e-commerce enterprise operating across 5 geographic regions and 4 sales channels (`Online Web`, `Mobile App`, `Retail Store`, `Wholesale Partner`).
* **Data Source Decision (Section 3b):** Uses a **100% reproducible synthetic relational dataset** (`scripts/generate_data.py`, `RANDOM_SEED = 42`) spanning **24 months (`2024-01-01` to `2025-12-31`)** with `15,000` base orders (`15,150` raw rows after duplicate injection) across interconnected raw CSV tables in `data/raw/` and 10 controlled data-quality issue types. Synthetic generation was chosen over public CSVs to guarantee multi-table referential relationships, realistic driver correlations, seasonality, order lifecycle statuses (`Completed`, `Returned`, `Pending`, `Cancelled`), and exact manifest-based QA verification.

---

## 2. Primary Entity & Fact Grain
* **Primary Entity:** Retail Sales Order Transaction (`FACT_SALES`).
* **Fact Grain:** One row in `FACT_SALES` represents **one validated retail sales order (`sales_id`)** linked to an order date, ship date (nullable for Pending/Cancelled), product, region/channel, customer segment, and sales representative.
* **Secondary / Staging Entity:** `STG_SALES_RAW` captures all raw incoming records including duplicates, malformed records, and legitimately empty Pending/Cancelled orders prior to cleaning.

---

## 3. Outcomes Analyzed
1. **`gross_sales` (`unit_price * quantity`):** Gross order revenue before promotional discounts.
2. **`discount_amount`:** Promotional deduction applied when `is_promo_applied = True`.
3. **`net_sales`:** Realized revenue (`gross_sales - discount_amount`) for Completed orders (`0` / `NULL` for non-fulfilled orders).
4. **`order_status` & `return_rate_pct`:** Lifecycle outcomes (`Completed`, `Returned`, `Pending`, `Cancelled`), with `Returned` orders (~6%) and `Pending`/`Cancelled` orders (~8%) modeled realistically.
5. **`fulfillment_days`:** Delivery lead time (`ship_date - order_date`) for fulfilled orders.

---

## 4. Interconnected Tables (6-Table Star Schema + Staging)
1. **`FACT_SALES`** (Fact): `sales_id` (PK), `order_date_key` (FK -> `DIM_DATE`), `ship_date_key` (FK -> `DIM_DATE`, nullable), `product_id` (FK), `region_id` (FK), `segment_id` (FK), `rep_id` (FK), `quantity`, `unit_price`, `gross_sales`, `discount_amount`, `net_sales`, `is_promo_applied`, `order_status`, `fulfillment_days`.
2. **`DIM_DATE`** (Role-Playing Dimension for Order Date & Ship Date): `date_key` (PK, `YYYYMMDD`), `full_date`, `year_num`, `quarter_num`, `month_num`, `month_name`, `year_month`, `day_of_week`, `is_weekend`.
3. **`DIM_PRODUCT`** (Dimension): `product_id` (PK), `product_name`, `product_category`, `sub_category`, `base_unit_price`, `unit_cost`.
4. **`DIM_REGION`** (Dimension): `region_id` (PK), `region_name` (`North`, `South`, `East`, `West`, `Central`), `state_or_city`, `sales_channel` (`Online Web`, `Mobile App`, `Retail Store`, `Wholesale Partner`).
5. **`DIM_CUSTOMER_SEGMENT`** (Dimension): `segment_id` (PK), `segment_name` (`Consumer`, `Corporate`, `VIP Loyalty`), `customer_gender` (`Male`, `Female`, `Other`), `age_group` (`18-24`, `25-34`, `35-44`, `45-54`, `55+`).
6. **`DIM_SALES_REP`** (Dimension): `rep_id` (PK), `sales_representative`, `rep_tier` (`Senior`, `Mid-Level`, `Associate`).
7. **`STG_SALES_RAW`** (Staging / Exception Table): Raw ingested orders prior to validation.

---

## 5. Slicing Dimensions
* **Time:** `year_num`, `quarter_num`, `year_month`, `full_date`, `is_weekend`
* **Category:** `product_category` -> `sub_category` -> `product_name`
* **Geography & Channel:** `region_name` -> `state_or_city`, `sales_channel`
* **Segment:** `segment_name`, `customer_gender`, `age_group`
* **People:** `rep_tier`, `sales_representative`

---

## 6. Realistic Drivers, Noise & Seasonality
1. **Q4 Holiday & Back-to-School Seasonality:** Order volume and basket size peak in **November–December (`+30%` uplift)** and **March/August (`+12%` uplift)**, while **February (`-12%`)** dips.
2. **Channel & Segment Economics:** `Wholesale Partner` and `VIP Loyalty` orders carry higher quantities (`2–6` units) and higher AOV than `Mobile App` orders.
3. **Promo Discount & Return Dynamics:** Promotional orders (`is_promo_applied = True`, `~38%` of orders) apply `8%–22%` discounts (`Electronics` and `Apparel` run steeper promos); `Apparel` and `Footwear` exhibit higher return rates (`~9–11%`) than `Groceries`/`Books` (`~3–4%`).
4. **Rep Experience Effect:** `Senior` representatives close higher-ticket Corporate/VIP orders with faster fulfillment coordination.
5. **Random Gaussian & Uniform Noise:** Natural transaction-level jitter prevents deterministic linearity.

---

## 7. Measurable KPIs (10 KPIs)

| # | KPI | Formula | Numerator | Denominator | Period |
|---:|---|---|---|---|---|
| 1 | **Total Gross Sales** | `SUM(CASE WHEN order_status = 'Completed' THEN gross_sales ELSE 0 END)` | Gross sales of Completed orders | — | Selected period |
| 2 | **Total Net Sales** | `SUM(CASE WHEN order_status = 'Completed' THEN net_sales ELSE 0 END)` | Net sales of Completed orders | — | Selected period |
| 3 | **Total Valid Orders** | `COUNT(DISTINCT sales_id)` | All retained orders (`Completed`, `Returned`, `Pending`, `Cancelled`) | — | Selected period |
| 4 | **Completed Order Rate (%)** | `COUNT(Completed) / NULLIF(COUNT(*), 0) * 100` | Completed orders | Total valid orders | Selected period |
| 5 | **Return Rate (%)** | `COUNT(Returned) / NULLIF(COUNT(Completed + Returned), 0) * 100` | Returned orders | Fulfilled (`Completed + Returned`) orders | Selected period |
| 6 | **Average Order Value (AOV)** | `SUM(Completed gross_sales) / NULLIF(COUNT(Completed), 0)` | Completed Gross Sales | Completed order count | Selected period |
| 7 | **Average Discount Rate (%)** | `SUM(Completed discount) / NULLIF(SUM(Completed gross_sales), 0) * 100` | Completed Discount | Completed Gross Sales | Selected period |
| 8 | **Average Fulfillment Days** | `AVG(fulfillment_days)` (where not null) | Sum of `(ship_date - order_date)` | Fulfilled orders with valid ship date | Selected period |
| 9 | **MoM Net Sales Growth (%)** | `(Net_t - Net_{t-1}) / NULLIF(Net_{t-1}, 0) * 100` | Monthly Net Sales Delta | Prior Month Net Sales | Calendar Month |
| 10 | **Top-3 Category Share (%)** | `SUM(Top3_Net_Sales) / NULLIF(Total_Net_Sales, 0) * 100` | Net sales of Top 3 Categories | Total Net Sales | Selected period |

---

## 8. Topic-Specific Techniques (Appendix A — Retail & E-Commerce)
* Star-schema modeling with role-playing `DIM_DATE` (`order_date_key` and `ship_date_key`)
* Order lifecycle separation (retaining `Pending`/`Cancelled` without computing outcome revenue on them)
* Window-function time-series (`LAG()` MoM growth, `SUM() OVER` cumulative sales) across 24 months
* Category & rep ranking (`RANK()`, `DENSE_RANK()`, `ROW_NUMBER()`) and Pareto concentration via CTEs
* Cross-tool reconciliation (`<= 0.1%` variance across Cleaned CSV, SQL, Power BI DAX, and Streamlit)

---

## 9. Ethics & Privacy Notes
* 100% synthetic data generated programmatically with `RANDOM_SEED = 42`. No real customer names, card numbers, emails, or personal records exist anywhere in the repository.
* Demographic attributes (`customer_gender`, `age_group`) are used strictly for aggregate merchandising/segment analysis.
