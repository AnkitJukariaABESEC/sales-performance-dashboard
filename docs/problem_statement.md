# Problem Definition — Sales Performance Dashboard

## 1. Problem Statement
Retail leadership currently relies on raw transactional CSV exports (`sales_100k.csv`) that contain incomplete records and over 35,000 unstandardized locality names, preventing reliable tracking of revenue, discounting, and regional performance. Without a structured Star Schema and reconciled analytics pipeline, executive metrics risk silent distortion across Python scripts, SQL queries, and BI dashboards. This project builds an end-to-end, reproducible analytics pipeline that cleans and models 100,000 retail transactions, verifies totals within a strict `0.1%` reconciliation tolerance across Oracle SQL and Python, and delivers interactive decision-support dashboards in Power BI and Streamlit.

---

## 2. Four Measurable Project Objectives
1. **Audit & Clean Raw Data with 100% Accountability:** Process all `100,000` rows of `data/raw/sales_100k.csv` and all controlled QA edge-case batches, quarantining invalid/incomplete records (`10,000` null rows) with a complete log (`reports/data_quality_log.csv`) and `0` silent deletions.
2. **Build a Reconciled Oracle SQL Star Schema:** Model `FACT_SALES` and 5 dimensions (`DIM_DATE`, `DIM_PRODUCT`, `DIM_REGION`, `DIM_CUSTOMER_SEGMENT`, `DIM_SALES_REP`) with `>= 10` analytical SQL queries/views achieving `<= 0.1%` total gross sales variance against the raw CSV (`$49,515,372.53`).
3. **Deliver Multi-Platform Interactive Visualizations:** Compute `10` documented KPIs (`reports/kpis.json`), generate `>= 6` publication-ready Matplotlib/Seaborn charts (`reports/charts/`), and provide both a **3-page Power BI design** (`.pbix` + `.dax` + build guide) and a live **Streamlit web dashboard** (`app/streamlit_app.py`) with `>= 4` interactive slicers/filters.
4. **Ensure Full Reproducibility & Documentation:** Package a self-contained Jupyter Notebook (`notebooks/Sales_Performance_Dashboard_Analysis.ipynb`), SRS, Data Dictionary, ER/Star-Schema diagrams, insights report, and automated verification tests passing end-to-end.

---

## 3. Business Questions
1. **Volume:** How many validated orders and how much Gross/Net revenue were generated across the Jan 1 – Sep 10, 2024 operating window?
2. **Rate:** What is the overall Average Discount Rate (`Discount / Gross Sales`), and how does it vary across product categories and customer segments?
3. **Segment Comparison:** How do order volume, Gross Sales, and Average Order Value (AOV) compare across `Customer_Gender` and `Age_Group` bands (`18-24` through `55+`)?
4. **Trend Over Time:** How do monthly Gross Sales, cumulative revenue, and Month-over-Month (MoM) growth evolve across 2024, and what is the impact of the partial September cutoff?
5. **Driver / Relationship:** How strongly does `Discount` correlate with `Sales_Amount` across categories, and does daily run-rate stay stable despite calendar-length differences?
6. **Top & Bottom Performers:** Which product categories, `region_group` buckets, and sales representatives rank in the Top 10 and Bottom 5 by Gross Sales and AOV?

---

## 4. Project Scope and Limitations
* **Scope:** Covers raw ingestion, automated QA validation, Oracle SQL star-schema modeling, SQL/Python cross-verification, Matplotlib/Seaborn visual analysis, Jupyter Notebook walkthrough, Power BI Desktop reporting, and an interactive Streamlit dashboard.
* **Limitations:**
  * **8.3-Month Window:** `sales_100k.csv` spans `2024-01-01` to `2024-09-10` (`254` dates); September is a partial 10-day month (`Sep 1–10`), making raw MoM comparisons for September misleading without daily run-rate normalization.
  * **Category-Level Product Grain:** No SKU or unit-quantity column exists in `sales_100k.csv`, so product analysis operates at the 24-category level.
  * **Synthetic/Faker Locality Strings:** `Sales_Region` contains `38,107` synthetic city names; regional aggregation uses derived prefix buckets (`North`, `South`, `East`, `West`, `Lake`, `Port`, `New`, `Other`).
  * **Oracle Local Availability:** Oracle Server does not run natively on Windows 11 Home, so Oracle DDL/views were executed via **Oracle FreeSQL (26ai)** while automated local CI verification mirrors the exact SQL logic via Python `sqlite3`.

---

## 5. Measurable KPIs (with Explicit Numerators, Denominators & Zero-Division Safety)

| # | KPI Name | Formula | Numerator | Denominator | Period |
|---:|---|---|---|---|---|
| 1 | **Total Gross Sales** | `SUM(sales_amount)` | Sum of `sales_amount` over valid orders | — | Selected filter period |
| 2 | **Total Net Sales** | `SUM(net_sales)` | Sum of `(sales_amount - discount_amount)` | — | Selected filter period |
| 3 | **Total Orders** | `COUNT(DISTINCT sales_id)` | Distinct validated `sales_id` | — | Selected filter period |
| 4 | **Total Discount** | `SUM(discount_amount)` | Sum of `discount_amount` | — | Selected filter period |
| 5 | **Average Order Value (AOV)** | `SUM(sales_amount) / NULLIF(COUNT(DISTINCT sales_id), 0)` | Total Gross Sales | Total Orders | Selected filter period |
| 6 | **Average Discount Rate (%)** | `SUM(discount_amount) / NULLIF(SUM(sales_amount), 0) * 100` | Total Discount | Total Gross Sales | Selected filter period |
| 7 | **Net-to-Gross Retention (%)** | `SUM(net_sales) / NULLIF(SUM(sales_amount), 0) * 100` | Total Net Sales | Total Gross Sales | Selected filter period |
| 8 | **MoM Sales Growth (%)** | `(Sales_t - Sales_{t-1}) / NULLIF(Sales_{t-1}, 0) * 100` | `Sales_t - Sales_{t-1}` | `Sales_{t-1}` | Calendar Month |
| 9 | **Top-10 Category Share (%)** | `SUM(Top10_Gross_Sales) / NULLIF(Total_Gross_Sales, 0) * 100` | Gross Sales of Top 10 Categories | Total Gross Sales | Selected filter period |
| 10 | **Daily Run-Rate Sales** | `SUM(sales_amount) / NULLIF(COUNT(DISTINCT date_key), 0)` | Total Gross Sales | Distinct active sale dates | Selected filter period |
