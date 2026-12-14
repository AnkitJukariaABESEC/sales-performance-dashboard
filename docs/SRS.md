# Software Requirements Specification (SRS) — Sales Performance Dashboard

## 1. Introduction
* **Purpose:** Specify functional, non-functional, data, and acceptance requirements for the synthetic **Sales Performance Dashboard** analytics project (`sales-performance-dashboard`).
* **Scope:** End-to-end pipeline covering `scripts/generate_data.py`, `scripts/clean_data.py`, Oracle SQL Star Schema (`sql/oracle_*.sql`), `scripts/analyze_data.py`, `notebooks/Sales_Performance_Dashboard_Analysis.ipynb`, Power BI artifacts (`powerbi/`), and `app/streamlit_app.py`.
* **Objectives:** Ensure reproducible synthetic generation (`seed=42`), complete QA manifest reconciliation, `<= 0.1%` Net Sales variance across Python/SQL/BI tools, and multi-dimensional interactive filtering.
* **Intended Audience:** B.Tech Data Analytics evaluators, retail decision-makers, and data analysts.

---

## 2. Overall Description
* **User Roles:** Data Analyst (runs generation, cleaning, SQL, and EDA), Retail Decision-Maker (filters Power BI & Streamlit dashboards), Academic Evaluator (reviews SRS, manifests, SQL, notebook, and git repo).
* **System Environment:** Windows 11, Python 3.12 (`pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `nbconvert`), Oracle SQL (19c/21c/23ai/26ai FreeSQL), Microsoft Power BI Desktop.
* **Constraints & Assumptions:** Relative paths from project root; synthetic data only; `Pending`/`Cancelled` rows retain `NULL` revenue/ship fields without synthetic zero imputation.

---

## 3. Functional Requirements

| ID | Area | Requirement Description | Priority |
|---|---|---|---|
| **FR1** | Data Generation | `scripts/generate_data.py` shall generate 5 interconnected raw CSVs spanning 24 months (`2024–2025`) with fixed `RANDOM_SEED = 42` and realistic drivers/seasonality. | High |
| **FR2** | QA Injection | Generator shall inject 10 controlled data-quality issue types (including legitimately empty `Pending`/`Cancelled` rows) into `data/raw/` and log counts in `reports/injected_issues_manifest.csv`. | High |
| **FR3** | Data Cleaning | `scripts/clean_data.py` shall read all `data/raw/*.csv`, deduplicate, standardize labels/flags, parse mixed dates, clear negative durations, enforce FK integrity, and write `data/clean/*.csv` + `reports/data_quality_log.csv`. | High |
| **FR4** | Database Schema | `sql/oracle_schema.sql` shall define `FACT_SALES`, role-playing `DIM_DATE`, `DIM_PRODUCT`, `DIM_REGION`, `DIM_CUSTOMER_SEGMENT`, `DIM_SALES_REP`, and `STG_SALES_RAW` with PK/FK/CHECK constraints. | High |
| **FR5** | SQL Analytics | `sql/oracle_queries.sql` & `sql/oracle_views.sql` shall implement `>= 10` Oracle SQL queries/views using `JOIN`, `LEFT JOIN`, `GROUP BY`, `HAVING`, `CASE WHEN`, `MEDIAN`, CTEs, `RANK`, `ROW_NUMBER`, and `LAG`. | High |
| **FR6** | KPI Calculation | `scripts/analyze_data.py` shall compute `10` documented KPIs with zero-division protection and export `reports/kpis.json`. | High |
| **FR7** | Visualization | `scripts/analyze_data.py` shall save `>= 6` labeled Matplotlib/Seaborn PNGs in `reports/charts/` from cleaned data only. | High |
| **FR8** | Power BI | Provide Power BI CSV exports, 3-page layout guide, theme JSON, and `.dax` measures with `>= 4` KPI cards and `>= 4` slicers. | High |
| **FR9** | Streamlit App | `app/streamlit_app.py` shall render multi-section navigation, `>= 4` KPI cards, `>= 4` Plotly charts, sidebar filters, dynamic insights, CSV download, and safe empty-filter handling. | High |
| **FR10** | Notebook & Docs | Provide executed 16-section Jupyter Notebook, `data_dictionary.*`, `er_diagram.mmd`, `star_schema.md`, `insights.md`, `requirements.txt`, and `README.md`. | Medium |

---

## 4. Non-Functional Requirements

| ID | Attribute | Requirement | Measurement Method | Expected Standard |
|---|---|---|---|---|
| **NFR1** | Reproducibility | Re-running scripts produces bit-identical counts and KPIs. | Run `generate_data.py` -> `clean_data.py` -> `analyze_data.py`. | Exact match on fixed seed `42` |
| **NFR2** | Data Accuracy | Net & Gross Sales reconcile across cleaned CSV, SQL, and Streamlit. | Automated check in `tests/verify_pipeline.py`. | `<= 0.1%` variance (`0.000%`) |
| **NFR3** | QA Completeness | Every injected issue type is detected and logged. | Compare `injected_issues_manifest.csv` vs `data_quality_log.csv`. | 100% issue-type coverage |
| **NFR4** | Performance | End-to-end generation, cleaning, and KPI build execute rapidly. | Total script runtime measurement. | `< 60 seconds` total |
| **NFR5** | Usability & Safety | Empty filters never crash Streamlit; charts have clear labels/legends. | `streamlit.testing.v1.AppTest` empty-filter test. | Zero uncaught exceptions |
| **NFR6** | Privacy & Ethics | Zero real PII or real financial records used. | Schema & generator audit. | 100% synthetic entities |

---

## 5. Data Requirements & Acceptance Criteria
* **Raw Files (`data/raw/`):** `raw_products.csv`, `raw_regions.csv`, `raw_customer_segments.csv`, `raw_sales_reps.csv`, `raw_sales_orders.csv`.
* **Clean Files (`data/clean/`):** `fact_sales.csv`, `dim_date.csv`, `dim_product.csv`, `dim_region.csv`, `dim_customer_segment.csv`, `dim_sales_rep.csv`, `sales_cleaned.csv`, `quarantined_invalid_rows.csv`.
* **Acceptance Criteria:** Every checklist item in Section 14 verified with automated passing tests (`verify_pipeline.py` and `test_streamlit_and_edge_cases.py`) and executed notebook.
