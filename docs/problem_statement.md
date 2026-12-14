# Problem Definition — Sales Performance Dashboard

## 1. Problem Statement
OmniRetail Commerce's multi-channel transactional exports suffer from duplicate order entries, mixed date formats, inconsistent category and promo-flag encodings, orphan foreign keys, and unseparated `Pending`/`Cancelled` statuses that distort revenue reporting. Without a normalized Star Schema and verified reconciliation checks, business teams risk miscalculating net sales, return rates, discount leakage, and seasonal trends across SQL and BI tools. This project builds an end-to-end, reproducible analytics pipeline that generates and cleans 24 months of synthetic multi-table retail data, validates Oracle SQL Star Schema queries within a `0.1%` reconciliation tolerance, and delivers executive dashboards in Power BI and Streamlit.

---

## 2. Four Measurable Project Objectives
1. **Reproducible Synthetic Generation & Controlled QA:** Generate `15,000` base multi-table transactions spanning `24` months (`2024-01-01` to `2025-12-31`) with `10` injected data-quality issue types logged in `reports/injected_issues_manifest.csv`.
2. **100% Auditable Data Cleaning:** Build `scripts/clean_data.py` to detect, standardize, or quarantine every injected error (retaining legitimately empty `Pending`/`Cancelled` records without computing revenue on them) so `reports/data_quality_log.csv` reconciles `100%` against the manifest.
3. **Reconciled Oracle SQL Star Schema:** Model `FACT_SALES` and `5` dimensions (`DIM_DATE` role-playing for order and ship dates) with `>= 10` analytical SQL queries/views achieving `<= 0.1%` Net Sales variance across CSV, SQL, Power BI, and Streamlit.
4. **Interactive Multi-Platform Reporting:** Compute `10` documented KPIs (`reports/kpis.json`), generate `>= 6` Matplotlib/Seaborn charts (`reports/charts/`), execute a 16-section Jupyter Notebook, and run a multi-section Streamlit web dashboard alongside a 3-page Power BI design.

---

## 3. Six Important Business Questions
1. **Volume:** How many total orders, completed orders, and net sales dollars did OmniRetail generate over the 24-month period (`2024–2025`)?
2. **Rate:** What are the overall **Return Rate (%)**, **Completed Order Rate (%)**, and **Average Discount Rate (%)**, and which product categories suffer the highest return rates?
3. **Segment Comparison:** How do Net Sales, Average Order Value (AOV), and Discount Rate compare across `Consumer`, `Corporate`, and `VIP Loyalty` segments and `sales_channel`?
4. **Trend Over Time:** How do monthly Net Sales, cumulative revenue, and MoM growth evolve across 2024–2025, particularly during Q4 holiday peaks?
5. **Driver / Relationship:** How strongly do promotional discounts (`is_promo_applied`), sales channel, and rep experience tier (`rep_tier`) drive basket size and fulfillment lead time?
6. **Top & Bottom Performers:** Which product categories, regions, and sales representatives rank in the Top 5 and Bottom 5 by Net Sales and AOV?

---

## 4. Project Scope and Limitations
* **Scope:** Covers synthetic relational data generation, Python cleaning, Oracle SQL Star Schema & analytical queries, Python visualizations, Jupyter Notebook walkthrough, 3-page Power BI documentation + DAX, and a live Streamlit web dashboard.
* **Limitations:**
  * **Synthetic Data:** Findings describe engineered drivers, seasonality, and relationships built into `scripts/generate_data.py`, not real-world corporate transactions.
  * **No Tax/Shipping Fee Modeling:** Revenue measures track `gross_sales`, `discount_amount`, and `net_sales`; shipping carrier fees and sales taxes are out of scope.
  * **Windows Home Environment:** Oracle SQL scripts are verified against Oracle-compatible DDL/views and tested locally via Python `sqlite3` mirror tests (with Oracle FreeSQL 26ai compatibility).

---

## 5. Measurable KPIs (Explicit Numerators, Denominators & Zero-Division Protection)

| # | KPI Name | Formula | Numerator | Denominator | Period |
|---:|---|---|---|---|---|
| 1 | **Total Gross Sales** | `SUM(Completed gross_sales)` | Gross sales of `Completed` orders | — | Selected period |
| 2 | **Total Net Sales** | `SUM(Completed net_sales)` | Net sales (`gross_sales - discount_amount`) of `Completed` orders | — | Selected period |
| 3 | **Total Valid Orders** | `COUNT(DISTINCT sales_id)` | All retained valid orders | — | Selected period |
| 4 | **Completed Order Rate (%)** | `COUNT(Completed) / NULLIF(COUNT(*), 0) * 100` | `Completed` orders | All valid retained orders | Selected period |
| 5 | **Return Rate (%)** | `COUNT(Returned) / NULLIF(COUNT(Completed + Returned), 0) * 100` | `Returned` orders | `Completed + Returned` orders | Selected period |
| 6 | **Average Order Value (AOV)** | `SUM(Completed gross_sales) / NULLIF(COUNT(Completed), 0)` | Completed Gross Sales | `Completed` order count | Selected period |
| 7 | **Average Discount Rate (%)** | `SUM(Completed discount) / NULLIF(SUM(Completed gross_sales), 0) * 100` | Completed Discount | Completed Gross Sales | Selected period |
| 8 | **Avg Fulfillment Days** | `AVG(fulfillment_days)` | Sum of `(ship_date - order_date)` | Fulfilled orders with valid ship date | Selected period |
| 9 | **MoM Net Sales Growth (%)** | `(Net_t - Net_{t-1}) / NULLIF(Net_{t-1}, 0) * 100` | `Net_t - Net_{t-1}` | `Net_{t-1}` | Calendar Month |
| 10 | **Top-3 Category Share (%)** | `SUM(Top3_Net_Sales) / NULLIF(Total_Net_Sales, 0) * 100` | Net sales of Top 3 Categories | Total Net Sales | Selected period |
