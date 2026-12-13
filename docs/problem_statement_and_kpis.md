# Problem Statement and KPI Definitions

## 1. Business Problem Statement

Retail leadership needs a reliable, end-to-end **Sales Performance Dashboard** to track revenue, order volume, discounting, monthly sales momentum, top-performing product categories, and regional performance across the 2024 sales dataset (`sales_100k.csv`).

Raw transactional exports contain incomplete records (missing sales amounts, discounts, and customer demographics) and high-cardinality city-level region names (38,000+ distinct locality strings) that make executive filtering difficult. This project establishes an auditable **Python -> Oracle SQL -> Power BI** analytics pipeline that:

1. Cleans, validates, and quarantines invalid records with full row-count and revenue reconciliation (`<= 0.1%` variance against the source CSV).
2. Models the data in an analytical **Star Schema** in Oracle Database.
3. Surfaces executive KPIs, monthly trends, regional performance, and top product rankings with interactive slicers and drill-down capabilities.

---

## 2. Dataset Scope & Design Assumptions

| Attribute | Value / Decision |
|---|---|
| Source File | `data/raw/sales_100k.csv` (100,000 rows, Jan 1, 2024 – Sep 10, 2024) |
| Product Granularity | `Product_Category` (24 categories). Because the source file has no SKU/product-name column, **Top 10 Products** ranks the top 10 `Product_Category` values by Total Sales. |
| Discount Interpretation | `Discount` values span `0.00` to `50.00` while `Sales_Amount` spans `100.01` to `1000.00` (`Discount <= Sales_Amount` in all rows). `Discount` is treated as a currency discount (`discount_amount`), giving `net_sales = sales_amount - discount_amount`. |
| Regional Hierarchy | `Sales_Region` contains >35k Faker-style city/locality names (e.g., `North Michael`, `Lake Josephmouth`). `dim_region` preserves exact `sales_region` and adds `region_group` (`North`, `South`, `East`, `West`, `Lake`, `Port`, `New`, `Other`) to enable clean slicing and `Region Group -> Sales Region` drill-down. |
| Incomplete Rows | Rows missing `Sales_Amount` (10,000 rows where `Sales_Amount`, `Discount`, `Customer_Age`, and `Customer_Gender` are all null) are quarantined to `data/cleaned/quarantined_null_rows.csv` rather than imputed, preserving exact raw sales totals (`0.000%` variance). |

---

## 3. KPI Definitions (6 Core KPIs — Exceeds Minimum of 5)

| # | KPI Name | Business Definition | SQL / DAX Formula |
|---|---|---|---|
| 1 | **Total Gross Sales** | Total gross sales revenue across all valid transactions. | `SUM(fact_sales.sales_amount)` |
| 2 | **Total Orders** | Count of unique valid sales transactions (`sales_id`). | `COUNT(DISTINCT fact_sales.sales_id)` |
| 3 | **Average Order Value (AOV)** | Mean gross revenue generated per transaction. | `SUM(sales_amount) / COUNT(DISTINCT sales_id)` |
| 4 | **Total Discount Given** | Total promotional/line-item discount amount applied. | `SUM(fact_sales.discount_amount)` |
| 5 | **Total Net Sales** | Gross sales minus discounts across valid orders. | `SUM(fact_sales.sales_amount - fact_sales.discount_amount)` |
| 6 | **MoM Sales Growth (%)** | Percentage change in monthly gross sales compared to the prior calendar month. | `(Current_Month_Sales - Prior_Month_Sales) / Prior_Month_Sales` |
| 7 | **Average Discount Rate (%)** | Average discount as a share of gross sales revenue. | `SUM(discount_amount) / SUM(sales_amount)` |

---

## 4. Measurable Acceptance Criteria Mapping

* **Top 10 Products & Monthly Trend Correct:** Verified by cross-checking Python (`pandas`), SQL analytical views (`RANK()`, `LAG()`, `SUM() OVER`), and Dashboard outputs.
* **Total Sales Reconciliation (`<= 0.1%`):** Raw CSV, cleaned CSV, star-schema `fact_sales`, SQL views, and Dashboard totals must match within `0.1%`.
* **>= 5 KPIs:** 7 KPIs defined above (6 primary cards + Average Discount Rate).
* **>= 3 Slicers:** Region Group / Sales Region, Product Category, Year-Month, and Customer Gender (4 slicers).
* **Key Test Cases Covered:** Null/duplicate rows, negative amounts, date format errors, and Region slicer filtering.
