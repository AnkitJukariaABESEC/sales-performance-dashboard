# Sales Performance Dashboard (`sales-performance-dashboard`)

An end-to-end, reproducible Retail & E-Commerce Data Analytics project built on a **24-month synthetic multi-table dataset** (`2024-01-01` to `2025-12-31`, `RANDOM_SEED = 42`) covering problem definition, SRS, synthetic data generation with 10 controlled QA anomalies, Python cleaning, Oracle SQL Star Schema & 12 analytical queries, Matplotlib/Seaborn charts, an executed 16-section Jupyter Notebook, Power BI 3-page documentation + DAX, and an interactive Streamlit web dashboard.

---

## 1. Overview & Problem Statement
OmniRetail Commerce's multi-channel transactional exports suffer from duplicate order entries, mixed date formats, inconsistent category and promo-flag encodings, orphan foreign keys, and unseparated `Pending`/`Cancelled` statuses that distort revenue reporting. Without a normalized Star Schema and verified reconciliation checks, business teams risk miscalculating net sales, return rates, discount leakage, and seasonal trends across SQL and BI tools. This project generates and cleans 24 months of synthetic retail data, verifies Oracle SQL Star Schema totals within a `<= 0.1%` tolerance (`0.000000%` achieved), and delivers interactive dashboards in Power BI and Streamlit.

---

## 2. Project Objectives
1. **Reproducible Synthetic Generation:** Generate `15,000` base multi-table transactions (`15,150` raw rows with duplicates) across `2024–2025` with `10` injected QA issues logged in `reports/injected_issues_manifest.csv`.
2. **100% Auditable Cleaning:** Clean all anomalies in `scripts/clean_data.py` (retaining `1,218` legitimately empty `Pending`/`Cancelled` rows) so `reports/data_quality_log.csv` matches the manifest `10/10`.
3. **Reconciled Oracle SQL Star Schema:** Model `FACT_SALES` + `5` dimensions (including role-playing `DIM_DATE`) with `12` analytical Oracle SQL queries and `0.000000%` Net Sales reconciliation variance (`$4,800,282.70`).
4. **Multi-Platform Analytics:** Compute `10` documented KPIs (`reports/kpis.json`), generate `7` charts (`reports/charts/`), execute a 16-section Jupyter Notebook, and test a live Streamlit web app (`app/streamlit_app.py`) alongside 3-page Power BI specs.

---

## 3. Technologies Used
* **Python 3.12:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `nbformat`, `nbconvert`, `sqlite3`
* **Oracle SQL:** DDL constraints, role-playing `DIM_DATE`, `JOIN`, `LEFT JOIN`, `GROUP BY`, `HAVING`, `CASE WHEN`, `MEDIAN`, CTEs, `RANK()`, `ROW_NUMBER()`, `LAG()`, `SUM() OVER`
* **Power BI Desktop:** Star Schema modeling, 14 DAX measures, theme JSON, 3-page layout guide
* **Streamlit:** Interactive multi-section Plotly web dashboard (`app/streamlit_app.py`)
* **Git & GitHub:** Version control and reproducible project hosting

---

## 4. Dataset Description (24-Month Synthetic Mode)
Generated reproducibly by [scripts/generate_data.py](scripts/generate_data.py) (`RANDOM_SEED = 42`):
* `data/raw/raw_products.csv`: `40` product SKUs across `8` categories (`Electronics`, `Home & Kitchen`, `Apparel`, `Sports & Outdoors`, `Beauty & Personal Care`, `Books & Media`, `Toys & Games`, `Office Supplies`)
* `data/raw/raw_regions.csv`: `100` region/city/channel records (`5` regions x `5` cities x `4` sales channels)
* `data/raw/raw_customer_segments.csv`: `45` segments (`Consumer`, `Corporate`, `VIP Loyalty` x `3` genders x `5` age groups)
* `data/raw/raw_sales_reps.csv`: `30` reps across `Senior`, `Mid-Level`, `Associate` tiers
* `data/raw/raw_sales_orders.csv`: `15,150` raw orders (`2024-01-01` to `2025-12-31`) with `10` controlled QA issue types; cleaned into `14,755` valid Star Schema rows in `data/clean/` (`12,652` Completed, `885` Returned, `604` Pending, `614` Cancelled; `245` hard-invalid quarantined).

See [docs/data_dictionary.md](docs/data_dictionary.md) and [docs/generator_logic.md](docs/generator_logic.md).

---

## 5. Architecture & Repository Structure

```text
sales-performance-dashboard/
├── app/
│   └── streamlit_app.py                     # Interactive Streamlit + Plotly web app
├── .streamlit/
│   └── config.toml                          # Streamlit theme configuration
├── data/
│   ├── raw/                                 # Synthetic raw tables & orders CSV
│   └── clean/                               # Cleaned Star Schema CSVs & quarantine file
├── docs/
│   ├── topic_design.md                      # Domain intake, drivers, 10 KPIs, Appendix A
│   ├── problem_statement.md                 # 3-sentence problem, objectives, questions
│   ├── SRS.md                               # Software Requirements Specification
│   ├── generator_logic.md                   # Public dataset benchmarks & synthetic logic
│   ├── data_dictionary.md / .csv            # Complete column & validation dictionary
│   ├── er_diagram.mmd                       # Mermaid ER diagram (role-playing DIM_DATE)
│   ├── star_schema.md                       # Star Schema relationships & draw.io guide
│   └── insights.md                          # Computed findings, recommendations, limitations
├── notebooks/
│   └── Sales_Performance_Dashboard_Analysis.ipynb  # Executed 16-section notebook
├── powerbi/
│   ├── dax_measures.dax                     # 14 DAX KPI measures
│   ├── power_query.m                        # Power Query M import template
│   ├── theme.json                           # Corporate navy theme
│   └── powerbi_build_guide.md               # 3-page layout & build instructions
├── reports/
│   ├── charts/                              # 7 Matplotlib/Seaborn PNG charts
│   ├── kpis.json                            # 10 computed KPIs + 24-month trend
│   ├── injected_issues_manifest.csv         # QA manifest
│   └── data_quality_log.csv                 # Cleaning audit log (10/10 match)
├── scripts/
│   ├── generate_data.py                     # Synthetic 24-month generator
│   ├── clean_data.py                        # Pandas cleaning & Star Schema exporter
│   ├── analyze_data.py                      # KPI calculator & 7-chart generator
│   └── build_notebook.py                    # Jupyter Notebook builder
├── sql/
│   ├── oracle_schema.sql                    # Oracle DDL (FACT_SALES + 5 DIM_* + STG)
│   ├── oracle_load.sql                      # Oracle post-load verification
│   ├── oracle_views.sql                     # Reusable analytical Oracle views
│   └── oracle_queries.sql                   # 12 documented analytical Oracle SQL queries
├── tests/
│   ├── verify_pipeline.py                   # SQLite mirror vs Pandas reconciliation tests
│   └── test_streamlit_and_edge_cases.py     # Streamlit UI & QA parity tests
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 6. Installation & Execution

```powershell
git clone https://github.com/AnkitJukariaABESEC/sales-performance-dashboard.git
cd sales-performance-dashboard
pip install -r requirements.txt

# Generate synthetic data, clean it, compute KPIs & charts, and verify all tests
python scripts\generate_data.py
python scripts\clean_data.py
python scripts\analyze_data.py
python tests\verify_pipeline.py
python tests\test_streamlit_and_edge_cases.py
```

---

## 7. Oracle SQL Execution
1. Run [sql/oracle_schema.sql](sql/oracle_schema.sql) in Oracle SQL Developer or Oracle FreeSQL (`26ai`).
2. Load cleaned CSVs from `data/clean/` (`DIM_DATE`, `DIM_PRODUCT`, `DIM_REGION`, `DIM_CUSTOMER_SEGMENT`, `DIM_SALES_REP`, then `FACT_SALES`) and verify with [sql/oracle_load.sql](sql/oracle_load.sql).
3. Create views via [sql/oracle_views.sql](sql/oracle_views.sql) and run the 12 documented queries in [sql/oracle_queries.sql](sql/oracle_queries.sql).
4. Local SQL verification runs via `python tests\verify_pipeline.py` (SQLite mirror views, separated from Oracle SQL files).

---

## 8. Jupyter Notebook
```powershell
python -m jupyter nbconvert --to notebook --execute --inplace notebooks\Sales_Performance_Dashboard_Analysis.ipynb
```

---

## 9. Streamlit Website (Local & Cloud Deployment)

### Run Locally
```powershell
streamlit run app/streamlit_app.py
```

### Deploy to Streamlit Community Cloud
1. Ensure `data/clean/*.csv`, `reports/data_quality_log.csv`, `.streamlit/config.toml`, and `requirements.txt` are committed on `main` (all relative paths resolve automatically).
2. On [share.streamlit.io](https://share.streamlit.io), select `AnkitJukariaABESEC/sales-performance-dashboard`, branch `main`, and main file path `app/streamlit_app.py`, then click **Deploy**.

---

## 10. Power BI Dashboard
Follow [powerbi/powerbi_build_guide.md](powerbi/powerbi_build_guide.md) using `data/clean/*.csv`, [powerbi/dax_measures.dax](powerbi/dax_measures.dax), [powerbi/power_query.m](powerbi/power_query.m), and [powerbi/theme.json](powerbi/theme.json) to build the 3-page `.pbix` report (`Executive Overview`, `Performance and Drivers`, `Segments and Details`). *(Note: `powerbi/Sales_Performance_Dashboard.pbix` and `screenshots/` reflect an earlier single-page snapshot on `sales_100k.csv` until manually refreshed in Power BI Desktop.)*

---

## 11. Key Findings, Limitations & Future Improvements
* **Key Findings:** `14,755` validated orders (`85.75%` Completed, `6.54%` fulfilled Return Rate) yielded **\$5,085,369.81** Gross Sales and **\$4,800,282.70** Net Sales (`\$401.94` AOV, `\$222.73` median, `5.61%` discount rate, `3.38` avg fulfillment days). **December 2025** peaked at **\$271,072.19** Net Sales; **Electronics** led categories (`39.49%` share), **Apparel** led returns (`11.70%`), **Wholesale Partner** led channels (`\$764.73` AOV), and **Senior** reps averaged `2.01` fulfillment days. See [docs/insights.md](docs/insights.md).
* **Limitations:** Synthetic dataset (`RANDOM_SEED = 42`), excludes shipping/tax fees, single-SKU-per-order grain.
* **Future Improvements:** Add multi-item basket line tables, net-margin profitability (`unit_cost`), and automated return-reason classification.
