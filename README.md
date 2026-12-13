# Sales Performance Dashboard (Python • Oracle SQL • Power BI)

End-to-end retail and e-commerce analytics project implementing **Project #1: Sales Performance Dashboard** on `sales_100k.csv` (100,000 raw records, Jan 2024 – Sep 2024).
Demo video link--https://drive.google.com/drive/u/0/folders/1JBAeP7MLb9jsgMnWllum8bse_3g9lgqL

---

## Architecture & Pipeline

```text
data/raw/sales_100k.csv (100,000 rows)
        │
        ▼  [python/clean_sales.py]  (pandas cleaning, test cases, star-schema export)
        ├──► data/cleaned/quarantined_null_rows.csv (10,000 incomplete rows)
        └──► data/star_schema/*.csv (90,000 valid fact rows + 5 dimensions)
                   │
                   ├──► [sql/01_ddl.sql, 03_queries_and_views.sql, 04_reconciliation.sql] (Oracle SQL)
                   ├──► [tests/verify_pipeline.py] (Automated SQL + pandas reconciliation suite)
                   └──► [powerbi/] (DAX measures, Power Query M, theme, build guide, interactive HTML dashboard)
```

---

## Key Metrics & Reconciliation Summary

| Stage | Row Count | Total Gross Sales | Variance vs Raw CSV |
|---|---:|---:|---|
| Raw CSV (`sales_100k.csv`) | 100,000 | \$49,515,372.53 | Baseline |
| Quarantined (Null `Sales_Amount`) | 10,000 | \$0.00 | Logged in Data-Quality Report |
| Cleaned Star Schema (`fact_sales.csv`) | 90,000 | \$49,515,372.53 | **0.000000%** (<= 0.1% PASS) |
| SQL Analytical Views (`v_sales_kpi_summary`) | 90,000 | \$49,515,372.53 | **0.000000%** (<= 0.1% PASS) |

---

## Repository Structure

* [python/clean_sales.py](python/clean_sales.py) — Cleans raw CSV, runs data-quality checks, quarantines null rows, and exports normalized Star Schema CSVs.
* [python/load_oracle.py](python/load_oracle.py) — Batch loads Star Schema CSVs into Oracle Database via `python-oracledb`.
* [python/build_dashboard.py](python/build_dashboard.py) — Generates [powerbi/interactive_dashboard.html](powerbi/interactive_dashboard.html) from verified Star Schema data.
* [sql/01_ddl.sql](sql/01_ddl.sql) — Oracle DDL (`DIM_DATE`, `DIM_PRODUCT`, `DIM_REGION`, `DIM_CUSTOMER_SEGMENT`, `DIM_SALES_REP`, `FACT_SALES`, indexes).
* [sql/02_load_sqlldr.ctl](sql/02_load_sqlldr.ctl) — SQL*Loader control file for `FACT_SALES`.
* [sql/03_queries_and_views.sql](sql/03_queries_and_views.sql) — Oracle views using `JOIN`, `GROUP BY`, `RANK()`, `DENSE_RANK()`, `LAG()`, and `SUM() OVER`.
* [sql/04_reconciliation.sql](sql/04_reconciliation.sql) — Oracle SQL row-count, total-sales, integrity, and region-slicer checks.
* [tests/verify_pipeline.py](tests/verify_pipeline.py) — Automated verification suite cross-checking `pandas` vs SQL views and all acceptance criteria.
* [docs/problem_statement_and_kpis.md](docs/problem_statement_and_kpis.md) — Business problem, assumptions, and 7 KPI definitions.
* [docs/star_schema_diagram.md](docs/star_schema_diagram.md) — Mermaid ER/Star-Schema diagram and table dictionary.
* [docs/data_quality_report.md](docs/data_quality_report.md) — Detailed profiling and test-case audit log.
* [docs/insights_summary.md](docs/insights_summary.md) — Executive findings and recommendations.
* [powerbi/dax_measures.dax](powerbi/dax_measures.dax), [powerbi/power_query.m](powerbi/power_query.m), [powerbi/theme.json](powerbi/theme.json), [powerbi/powerbi_build_guide.md](powerbi/powerbi_build_guide.md) — Power BI Desktop implementation package.
* [powerbi/interactive_dashboard.html](powerbi/interactive_dashboard.html) — Browser-ready interactive dashboard with 6 KPI cards, 4 slicers, and regional drill-down.

---

## How to Run Locally

```powershell
# 1. Clean data & build Star Schema CSVs
python python\clean_sales.py

# 2. Verify pipeline & SQL analytical views
python tests\verify_pipeline.py

# 3. Rebuild interactive HTML dashboard
python python\build_dashboard.py

# 4. (Optional, with Oracle DB) Load tables after running sql/01_ddl.sql
$env:ORACLE_USER="sales_bi"; $env:ORACLE_PASSWORD="your_password"; $env:ORACLE_DSN="localhost:1521/FREEPDB1"
python python\load_oracle.py
```
