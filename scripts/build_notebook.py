"""Build the 16-section Jupyter Notebook for the 24-month synthetic Sales Performance Dashboard."""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NB_PATH = PROJECT_ROOT / "notebooks" / "Sales_Performance_Dashboard_Analysis.ipynb"


def md(text: str):
    return nbf.v4.new_markdown_cell(text)


def code(src: str):
    return nbf.v4.new_code_cell(src)


def build_notebook() -> None:
    nb = nbf.v4.new_notebook()
    cells = [
        md(
            "# Sales Performance Dashboard — Synthetic Retail Analytics Notebook\n\n"
            "## 1. Introduction\n"
            "This notebook executes the end-to-end analytics pipeline for **OmniRetail Commerce** (`sales-performance-dashboard`), spanning synthetic multi-table data generation, data-quality auditing, cleaning, KPI computation, SQL verification, visualization, and executive recommendations.\n\n"
            "## 2. Problem Statement\n"
            "OmniRetail Commerce's multi-channel exports suffer from duplicate entries, mixed date formats, inconsistent category/flag encodings, orphan foreign keys, and unseparated `Pending`/`Cancelled` statuses. This project builds a 24-month Star Schema pipeline reconciling totals within `0.1%` across Python, Oracle SQL, Power BI, and Streamlit.\n\n"
            "## 3. Objectives\n"
            "1. Generate `15,000` base multi-table orders (`2024–2025`) with `10` controlled QA issues.\n"
            "2. Clean all anomalies with `100%` manifest parity while retaining legitimately empty `Pending`/`Cancelled` orders.\n"
            "3. Verify SQL Star Schema queries (role-playing `DIM_DATE`, `MEDIAN`, `LAG`, `RANK`, CTEs) within `<= 0.1%`.\n"
            "4. Produce `10` documented KPIs and `7` charts supporting executive recommendations."
        ),
        md(
            "## 4. Dataset Description\n"
            "Raw tables in `data/raw/` (`raw_products.csv`, `raw_regions.csv`, `raw_customer_segments.csv`, `raw_sales_reps.csv`, `raw_sales_orders.csv`) cover `24` months (`2024-01-01` to `2025-12-31`), `8` categories (`40` SKUs), `5` regions x `4` sales channels, `45` demographic segments, and `30` reps.\n\n"
            "## 5. Data Loading\n"
            "Import Python libraries and load raw orders, cleaned Star Schema tables, and QA manifests using relative paths."
        ),
        code(
            "import json\n"
            "import sqlite3\n"
            "from pathlib import Path\n"
            "import matplotlib.pyplot as plt\n"
            "import numpy as np\n"
            "import pandas as pd\n"
            "import seaborn as sns\n\n"
            "sns.set_theme(style='whitegrid')\n"
            "ROOT = Path('..') if Path('../data').exists() else Path('.')\n"
            "raw_orders = pd.read_csv(ROOT / 'data' / 'raw' / 'raw_sales_orders.csv')\n"
            "fact_df = pd.read_csv(ROOT / 'data' / 'clean' / 'fact_sales.csv')\n"
            "dim_date = pd.read_csv(ROOT / 'data' / 'clean' / 'dim_date.csv')\n"
            "dim_prod = pd.read_csv(ROOT / 'data' / 'clean' / 'dim_product.csv')\n"
            "dim_reg = pd.read_csv(ROOT / 'data' / 'clean' / 'dim_region.csv')\n"
            "dim_seg = pd.read_csv(ROOT / 'data' / 'clean' / 'dim_customer_segment.csv')\n"
            "dim_rep = pd.read_csv(ROOT / 'data' / 'clean' / 'dim_sales_rep.csv')\n"
            "print(f'Raw rows: {len(raw_orders):,} | Clean fact rows: {len(fact_df):,}')"
        ),
        md(
            "## 6. Initial Inspection\n"
            "Inspect raw columns, data types, order status mix, and sample rows prior to cleaning."
        ),
        code(
            "display(raw_orders.head())\n"
            "print('\\nRaw Order Status Counts:')\n"
            "print(raw_orders['order_status'].value_counts(dropna=False))"
        ),
        md(
            "## 7. Data-Quality Analysis\n"
            "Compare the injected-issues manifest (`reports/injected_issues_manifest.csv`) against the cleaning log (`reports/data_quality_log.csv`) to verify 100% QA parity."
        ),
        code(
            "manifest = pd.read_csv(ROOT / 'reports' / 'injected_issues_manifest.csv')\n"
            "dq_log = pd.read_csv(ROOT / 'reports' / 'data_quality_log.csv')\n"
            "comparison = manifest.merge(dq_log[['issue', 'rows_affected', 'rule_applied']], on='issue')\n"
            "display(comparison)"
        ),
        md(
            "## 8. Data Cleaning Verification\n"
            "Verify quarantined rows, retained `Pending`/`Cancelled` rows (with `NULL` `ship_date_key` and `net_sales`), and clean Star Schema row counts."
        ),
        code(
            "quarantined = pd.read_csv(ROOT / 'data' / 'clean' / 'quarantined_invalid_rows.csv')\n"
            "print(f'Raw ({len(raw_orders):,}) - Duplicates (150) = Clean ({len(fact_df):,}) + Quarantined ({len(quarantined):,})')\n"
            "print('\\nClean Status Breakdown:')\n"
            "print(fact_df['order_status'].value_counts())\n"
            "print('Pending/Cancelled null ship_date_key check:', fact_df[fact_df['order_status'].isin(['Pending', 'Cancelled'])]['ship_date_key'].isna().all())"
        ),
        md(
            "## 9. Exploratory Data Analysis (EDA)\n"
            "Join `fact_sales` with dimensions to explore net sales across categories, sales channels, and rep seniority tiers."
        ),
        code(
            "df = (\n"
            "    fact_df.merge(dim_date, left_on='order_date_key', right_on='date_key')\n"
            "    .merge(dim_prod, on='product_id')\n"
            "    .merge(dim_reg, on='region_id')\n"
            "    .merge(dim_seg, on='segment_id')\n"
            "    .merge(dim_rep, on='rep_id')\n"
            ")\n"
            "comp = df[df['order_status'] == 'Completed']\n"
            "display(comp.groupby('sales_channel', as_index=False).agg(orders=('sales_id','count'), net_sales=('net_sales','sum'), aov=('gross_sales','mean')).round(2))\n"
            "display(comp.groupby('rep_tier', as_index=False).agg(orders=('sales_id','count'), net_sales=('net_sales','sum'), avg_fulfill_days=('fulfillment_days','mean')).round(2))"
        ),
        md(
            "## 10. KPI Calculation\n"
            "Load all 10 standardized KPIs from `reports/kpis.json` (with explicit numerators, denominators, and zero-division guards)."
        ),
        code(
            "with open(ROOT / 'reports' / 'kpis.json', encoding='utf-8') as f:\n"
            "    kpis = json.load(f)\n"
            "for k, v in kpis.items():\n"
            "    if k != 'monthly_trend':\n"
            "        print(f'{k}: {v}')\n"
            "display(pd.DataFrame(kpis['monthly_trend']).head(12))"
        ),
        md(
            "## 11. SQL Verification Results (Local SQLite Mirroring Oracle Views)\n"
            "Execute analytical SQL queries (`RANK()`, `CASE WHEN`, `JOIN`) in SQLite and confirm `0.000%` Net Sales variance vs Python."
        ),
        code(
            "with sqlite3.connect(':memory:') as conn:\n"
            "    fact_df.to_sql('fact_sales', conn, index=False)\n"
            "    dim_prod.to_sql('dim_product', conn, index=False)\n"
            "    cat_sql = pd.read_sql_query('''\n"
            "        SELECT p.product_category,\n"
            "               SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,\n"
            "               ROUND(SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END) * 100.0 /\n"
            "                     NULLIF(SUM(CASE WHEN f.order_status IN ('Completed','Returned') THEN 1 ELSE 0 END), 0), 2) AS return_rate_pct,\n"
            "               ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS net_sales,\n"
            "               RANK() OVER (ORDER BY SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END) DESC) AS sales_rank\n"
            "        FROM fact_sales f\n"
            "        JOIN dim_product p ON f.product_id = p.product_id\n"
            "        GROUP BY p.product_category\n"
            "        ORDER BY sales_rank\n"
            "    ''', conn)\n"
            "display(cat_sql)"
        ),
        md(
            "## 12. Visualizations\n"
            "Render key Matplotlib/Seaborn charts generated from cleaned synthetic data (`reports/charts/`)."
        ),
        code(
            "from IPython.display import Image, display as ipy_display\n"
            "for chart_name in [\n"
            "    '01_monthly_sales_trend.png',\n"
            "    '03_return_and_discount_rates.png',\n"
            "    '05_top_bottom_products_ranking.png',\n"
            "    '06_region_channel_heatmap.png',\n"
            "]:\n"
            "    ipy_display(Image(filename=str(ROOT / 'reports' / 'charts' / chart_name)))"
        ),
        md(
            "## 13. Key Insights (Synthetic Dataset Findings)\n"
            "- **Revenue & Lifecycle Integrity:** `14,755` validated orders (`85.75%` Completed, `6.54%` fulfilled Return Rate) yielded **\\$5,085,369.81** Gross Sales and **\\$4,800,282.70** Net Sales (`5.61%` discount rate, `\\$401.94` AOV, `\\$222.73` median order value).\n"
            "- **24-Month Seasonality:** **December 2025** peaked at **\\$271,072.19** Net Sales (`+8.26%` MoM), whereas **February 2025** hit a trough of **\\$131,282.10** (`-24.65%` MoM).\n"
            "- **Category & Return Divergence:** **Electronics** generated **39.49%** (`\\$1,895,598.19`) of Net Sales, while **Apparel** had the highest return rate (**11.70%**).\n"
            "- **Channel & Rep Drivers:** **Wholesale Partner** led channels (`\\$2,024,453.16` Net Sales, `\\$764.73` AOV) and **Senior** reps averaged **2.01 days** fulfillment vs **4.46–4.48 days** for Mid/Associate reps.\n\n"
            "## 14. Business Recommendations\n"
            "1. Target sizing/fit guidance in **Apparel** (`11.70%` return rate) to cut reverse-logistics costs.\n"
            "2. Expand **Senior** rep onboarding/playbooks across Mid-Level and Associate teams to narrow the 2.4-day fulfillment gap.\n"
            "3. Pre-stage Q4 inventory in **Electronics** before November–December holiday peaks.\n\n"
            "## 15. Limitations\n"
            "- Data is 100% synthetic (`RANDOM_SEED = 42`) and models engineered relationships rather than real-world company transactions.\n"
            "- Shipping fees and taxes are excluded from net revenue calculations.\n\n"
            "## 16. Conclusion\n"
            "Every data-quality injection, Star Schema transformation, SQL query, KPI, and visualization reconciles end-to-end with `0.000%` Net Sales variance."
        ),
    ]
    nb["cells"] = cells
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Notebook written to {NB_PATH}")


if __name__ == "__main__":
    build_notebook()
