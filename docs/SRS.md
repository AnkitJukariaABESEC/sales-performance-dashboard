# Software Requirements Specification (SRS) — Sales Performance Dashboard

## 1. Introduction
* **1.1 Purpose:** Define functional, non-functional, data, and acceptance requirements for the end-to-end **Sales Performance Dashboard** analytics system (`sales-performance-dashboard`).
* **1.2 Scope:** Covers automated data ingestion/QA (`scripts/generate_data.py`, `scripts/clean_data.py`), relational Oracle SQL Star Schema storage and querying (`sql/`), Python KPI computation and charting (`scripts/analyze_data.py`), reproducible notebook exploration (`notebooks/`), Power BI Desktop reporting (`powerbi/`), and an interactive Streamlit web application (`app/streamlit_app.py`).
* **1.3 Objectives:** Eliminate silent data quality errors, maintain `<= 0.1%` revenue variance across all layers, provide 10 standardized KPIs, and enable multi-dimensional slicing across time, category, geography, and customer segments.
* **1.4 Intended Audience:** B.Tech Data Analytics academic evaluators, retail business decision-makers, data analysts, and repository maintainers.

---

## 2. Overall Description
* **2.1 User Roles:**
  * **Data Analyst:** Runs ingestion, cleaning, SQL reconciliation, and statistical/visual EDA scripts.
  * **Retail Decision-Maker:** Interacts with Power BI and Streamlit dashboards using slicers, drill-downs, and KPI cards to monitor sales performance.
  * **Academic / Technical Evaluator:** Reviews SRS, data dictionary, test logs, Oracle SQL scripts, Jupyter Notebook, and GitHub reproducibility.
* **2.2 System Environment:** Windows 11 Home (`64-bit`), Python `3.12` (`pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `nbconvert`), Oracle FreeSQL `26ai` (cloud browser SQL) / `sqlite3` local verification, Microsoft Power BI Desktop, Git.
* **2.3 Assumptions & Dependencies:**
  * Primary source `data/raw/sales_100k.csv` remains unmodified in `data/raw/`.
  * Relative file paths resolve from repository root so scripts and Streamlit run portably across machines.
  * Power BI `.pbix` editing requires Power BI Desktop on Windows; Oracle SQL execution requires an Oracle instance or Oracle FreeSQL.

---

## 3. Functional Requirements

| ID | Category | Requirement Description | Priority |
|---|---|---|---|
| **FR1** | Ingestion | System shall ingest `data/raw/sales_100k.csv` and companion raw QA batches using configurable relative paths. | High |
| **FR2** | QA Generation | `scripts/generate_data.py` shall reproducibly generate raw lookup extracts and an injected-issues QA batch (`seed=42`) documented in `reports/injected_issues_manifest.csv`. | High |
| **FR3** | Data Cleaning | `scripts/clean_data.py` shall detect and log nulls, duplicates, invalid dates, negative values, inconsistent flags/casings, and orphan FKs without silent deletion, exporting cleaned CSVs to `data/clean/`. | High |
| **FR4** | Database Storage | `sql/oracle_schema.sql` shall define `FACT_SALES`, `DIM_DATE`, `DIM_PRODUCT`, `DIM_REGION`, `DIM_CUSTOMER_SEGMENT`, `DIM_SALES_REP`, and `STG_SALES_RAW` with PK/FK/CHECK constraints and indexes. | High |
| **FR5** | SQL Analysis | `sql/oracle_queries.sql` and `sql/oracle_views.sql` shall provide `>= 10` Oracle-compatible analytical queries and views (`JOIN`, `GROUP BY`, `CASE WHEN`, CTEs, `RANK`, `ROW_NUMBER`, `LAG`, `MEDIAN`). | High |
| **FR6** | KPI Engine | `scripts/analyze_data.py` shall calculate `10` documented KPIs with zero-division guards and save them to `reports/kpis.json`. | High |
| **FR7** | Visualization | `scripts/analyze_data.py` shall generate `>= 6` labeled Matplotlib/Seaborn charts in `reports/charts/` from cleaned data only. | High |
| **FR8** | Power BI | Provide Power BI `.pbix`, `.dax` measures, theme JSON, CSV exports, and 3-page layout/build instructions with `>= 5` KPIs and `>= 3` slicers. | High |
| **FR9** | Streamlit App | `app/streamlit_app.py` shall provide multi-section navigation, `>= 4` KPI cards, `>= 4` Plotly charts, sidebar filters, dynamic insights, CSV download, and empty-filter protection. | High |
| **FR10** | Reporting | System shall produce `docs/data_dictionary.*`, `docs/insights.md`, `notebooks/Sales_Performance_Dashboard_Analysis.ipynb`, and `README.md`. | Medium |

---

## 4. Non-Functional Requirements

| ID | Attribute | Requirement | Measurement Method | Expected Standard |
|---|---|---|---|---|
| **NFR1** | Performance | Data cleaning and KPI scripts execute swiftly on `100,000` rows. | Wall-clock runtime of `clean_data.py` and `analyze_data.py`. | `< 30 seconds` per script |
| **NFR2** | Data Accuracy | Total Gross Sales reconciles across Raw CSV, Cleaned CSV, SQL, and Dashboards. | Automated assertion in `tests/verify_pipeline.py`. | `<= 0.1%` variance (target `0.000%`) |
| **NFR3** | Reliability | Streamlit app and cleaning pipeline handle empty filters and corrupt inputs gracefully. | Empty-filter test & edge-case unit test suite. | Zero unhandled exceptions |
| **NFR4** | Reproducibility | All outputs reproduce identically across runs using fixed seeds and relative paths. | Re-running generator, cleaner, and notebook from scratch. | 100% deterministic outputs |
| **NFR5** | Maintainability | Code is modular across `scripts/`, `sql/`, `app/`, `tests/`, and `docs/`. | Directory & PEP-8/docstring review. | Clear single-responsibility modules |
| **NFR6** | Usability | Dashboards provide readable axes, currency formatting, and clear filter feedback. | Visual review of charts, Power BI, and Streamlit UI. | Clean labels, zero overlapping text |
| **NFR7** | Privacy & Ethics | No real PII or financial card data stored; protected attributes analyzed in aggregate only. | Data dictionary & raw CSV audit. | 0 PII leaks; aggregate-only usage |

---

## 5. Data Requirements
* **Raw Inputs:** `data/raw/sales_100k.csv` (`Unnamed: 0`, `Sales_ID`, `Product_Category`, `Sales_Amount`, `Discount`, `Sales_Region`, `Date_of_Sale`, `Customer_Age`, `Customer_Gender`, `Sales_Representative`) + `data/raw/qa_injected_batch.csv`.
* **Cleaned Outputs (`data/clean/` & `data/star_schema/`):** `fact_sales.csv`, `dim_date.csv`, `dim_product.csv`, `dim_region.csv`, `dim_customer_segment.csv`, `dim_sales_rep.csv`, `sales_cleaned.csv`, `quarantined_null_rows.csv`, `qa_cleaned_batch.csv`.

---

## 6. Acceptance Criteria
1. All `10` documented KPIs match between Python (`reports/kpis.json`), SQL (`sql/oracle_views.sql` / `tests/verify_pipeline.py`), and dashboards (`<= 0.1%` variance).
2. Top 10 product categories and monthly sales trend match identically across `pandas` and SQL.
3. `reports/data_quality_log.csv` accounts for 100% of real null rows (`10,000`) and 100% of QA injected issues in `reports/injected_issues_manifest.csv`.
4. All `>= 6` charts, `Sales_Performance_Dashboard_Analysis.ipynb`, and `app/streamlit_app.py` execute cleanly without runtime errors.
