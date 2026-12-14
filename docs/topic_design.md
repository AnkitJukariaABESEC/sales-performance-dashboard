# Topic Intake and Domain Design — Sales Performance Dashboard

**Project Topic:** Sales Performance Dashboard (`sales-performance-dashboard`)  
**Domain (Appendix A):** Retail and E-Commerce  
**Document Version:** 1.0  

---

## 1. Organization Context & Data Source
* **Context:** OmniRetail Commerce, a multi-category retail and e-commerce organization tracking line-level sales transactions across regional markets and sales representatives.
* **Primary Source:** Existing raw dataset `data/raw/sales_100k.csv` (`100,000` raw transaction records spanning `2024-01-01` to `2024-09-10`, covering `24` product categories, `38,107` locality strings, and `71,060` sales representative names).
* **Companion QA Test Batch:** To demonstrate automated detection and remediation of all 8+ controlled data-quality issue types (duplicates, bad dates, negative amounts, orphan foreign keys, inconsistent flags/casings, negative durations, and legitimately empty pending/cancelled statuses) without altering the primary `sales_100k.csv` figures used by the existing Power BI `.pbix`, `scripts/generate_data.py` generates a deterministic synthetic QA batch (`data/raw/qa_injected_batch.csv`) and raw lookup extracts alongside `reports/injected_issues_manifest.csv`.

---

## 2. Primary Entity & Fact Grain
* **Primary Entity:** Retail Sales Transaction (`FACT_SALES`).
* **Fact Grain:** One row in `FACT_SALES` represents **one validated retail sales transaction (`sales_id`)** on a specific calendar date, for one product category, in one regional locality, sold by one sales representative to one customer segment.
* **Secondary Event / Audit Grain:** `STG_SALES_RAW` (and `quarantined_null_rows.csv` / `qa_injected_batch.csv`) captures raw ingestion records including incomplete, pending/cancelled, or quarantined transactions before business filtering.

---

## 3. Outcomes Analyzed
1. **`sales_amount` (Gross Sales):** Primary transaction revenue before promotional deductions (`$100.01` to `$1,000.00`).
2. **`discount_amount`:** Promotional currency deduction applied to the order (`$0.00` to `$50.00`).
3. **`net_sales`:** Realized revenue after discount (`sales_amount - discount_amount`).
4. **`discount_rate_pct`:** Discount intensity (`discount_amount / sales_amount * 100`).
5. **`order_status` (in QA/staging lifecycle):** Completed vs. Pending/Cancelled/Returned exceptions (ensuring legitimately empty outcome fields are retained without inflating revenue).

---

## 4. Interconnected Tables (6-Table Star Schema + Staging)
1. **`FACT_SALES`** (Fact): `sales_id` (PK), `date_key` (FK), `product_id` (FK), `region_id` (FK), `segment_id` (FK), `rep_id` (FK), `sales_amount`, `discount_amount`, `net_sales`, `customer_age`, `order_status`.
2. **`DIM_DATE`** (Dimension): `date_key` (PK, `YYYYMMDD`), `full_date`, `year_num`, `quarter_num`, `month_num`, `month_name`, `year_month`, `day_of_week`, `is_weekend`.
3. **`DIM_PRODUCT`** (Dimension): `product_id` (PK), `product_category` (`24` categories), `category_tier`.
4. **`DIM_REGION`** (Dimension): `region_id` (PK), `sales_region` (locality), `region_group` (`North`, `South`, `East`, `West`, `Lake`, `Port`, `New`, `Other`).
5. **`DIM_CUSTOMER_SEGMENT`** (Dimension): `segment_id` (PK), `customer_gender` (`Male`, `Female`, `Other`), `age_group` (`18-24`, `25-34`, `35-44`, `45-54`, `55+`).
6. **`DIM_SALES_REP`** (Dimension): `rep_id` (PK), `sales_representative`.
7. **`STG_SALES_RAW`** (Staging / Exception Table): Raw uncleaned ingestion audit table.

---

## 5. Slicing Dimensions
* **Time:** `year_num`, `quarter_num`, `year_month`, `full_date`, `is_weekend`
* **Category:** `product_category` (24 categories)
* **Geography:** `region_group` -> `sales_region` (hierarchical drill-down)
* **Segment:** `customer_gender`, `age_group`
* **People:** `sales_representative`

---

## 6. Realistic Drivers, Noise & Seasonality
1. **Calendar-Day Effect:** Shorter months (February, 29 days in 2024) exhibit lower monthly totals (`-6.52%` MoM) than 31-day months (March, July, August).
2. **Partial-Month Cutoff:** September 2024 spans only `2024-09-01` to `2024-09-10` (10 days), driving a sharp nominal drop (`-67.60%` MoM) while daily run-rate remains stable.
3. **Category Mix & Basket Size:** 24 categories distribute revenue evenly (`~4.0%–4.3%` share each), with `Movies` leading slightly via higher AOV (`$555.81`).
4. **Discount Intensity:** Independent uniform discount (`$0–$50`, `~4.53%` of gross sales) creates predictable gross-to-net spread.
5. **Age-Band Span:** The `55+` cohort covers ages `55–69` (15-year width vs 10-year width for `25-34`, `35-44`, `45-54`), generating higher segment volume despite stable AOV (`~$543–$555`).
6. **Upstream ETL Noise:** `10.0%` (`10,000` rows) in `sales_100k.csv` lack all four monetary/demographic values simultaneously.

---

## 7. Measurable KPIs (10 KPIs)

| # | KPI | Formula | Numerator | Denominator | Period |
|---:|---|---|---|---|---|
| 1 | **Total Gross Sales** | `SUM(sales_amount)` | Sum of valid gross sales | — (Count/Sum) | Selected period |
| 2 | **Total Net Sales** | `SUM(sales_amount - discount_amount)` | Sum of net realized sales | — (Count/Sum) | Selected period |
| 3 | **Total Orders** | `COUNT(DISTINCT sales_id)` | Distinct valid orders | — (Count) | Selected period |
| 4 | **Average Order Value (AOV)** | `SUM(sales_amount) / NULLIF(COUNT(DISTINCT sales_id), 0)` | Total Gross Sales | Total Orders | Selected period |
| 5 | **Total Discount** | `SUM(discount_amount)` | Sum of discounts granted | — (Count/Sum) | Selected period |
| 6 | **Average Discount Rate (%)** | `SUM(discount_amount) / NULLIF(SUM(sales_amount), 0) * 100` | Total Discount | Total Gross Sales | Selected period |
| 7 | **Net-to-Gross Retention (%)** | `SUM(net_sales) / NULLIF(SUM(sales_amount), 0) * 100` | Total Net Sales | Total Gross Sales | Selected period |
| 8 | **MoM Sales Growth (%)** | `(Current_Month - Prior_Month) / NULLIF(Prior_Month, 0) * 100` | Monthly Gross Sales Delta | Prior Month Gross Sales | Monthly |
| 9 | **Top-10 Category Share (%)** | `SUM(Top10_Sales) / NULLIF(Total_Gross_Sales, 0) * 100` | Top 10 Categories Sales | Total Gross Sales | Selected period |
| 10 | **Daily Run-Rate Sales** | `SUM(sales_amount) / NULLIF(COUNT(DISTINCT date_key), 0)` | Total Gross Sales | Active Selling Days | Selected period |

---

## 8. Topic-Specific Techniques (Appendix A — Retail & E-Commerce)
* Star-schema dimensional modeling (`FACT_SALES` + 5 dimensions)
* Gross-vs-Net discount margin analysis
* Window-function time-series tracking (`LAG()` MoM growth, `SUM() OVER` cumulative revenue)
* Top-N & Bottom-N ranking (`RANK()`, `DENSE_RANK()`, `ROW_NUMBER()`)
* Pareto / category concentration analysis via CTEs
* Geographic hierarchy drill-down (`region_group -> sales_region`)
* Cross-tool numerical reconciliation (`<= 0.1%` variance across Raw CSV, Cleaned CSV, SQL, Power BI, and Streamlit)

---

## 9. Data-Source Decision (Section 3)
* **Benchmarked Public Datasets:** Evaluated UCI Online Retail (`541,909` rows, `CC BY 4.0`), Kaggle Brazilian E-Commerce by Olist (`~99,441` orders, `CC BY-NC-SA 4.0`), and Sample Superstore (`~9,994` rows).
* **Selected Strategy (Hybrid):** Retain the user-supplied `data/raw/sales_100k.csv` (`100,000` rows, `$49,515,372.53` gross sales) as the **authoritative production raw dataset** so all existing Power BI `.pbix`, Oracle FreeSQL screenshots, and demo deliverables stay 100% synchronized. Pair it with `scripts/generate_data.py` (fixed seed `42`) to emit normalized raw lookup extracts and a deterministic 500-row QA batch (`data/raw/qa_injected_batch.csv`) exercising all 10 data-quality injection rules documented in `reports/injected_issues_manifest.csv`.

---

## 10. Ethics & Privacy Notes
* `sales_100k.csv` uses UUID transaction keys (`Sales_ID`), synthetic/Faker names (`Sales_Representative`, `Sales_Region`), and generalized demographic bands (`Customer_Age`, `Customer_Gender`). No real PII, financial card numbers, or home addresses exist in this project.
* Customer demographic attributes (`customer_gender`, `age_group`) are analyzed strictly at aggregate segment level for merchandising and UX insights—never for automated individual profiling or discriminatory pricing.
