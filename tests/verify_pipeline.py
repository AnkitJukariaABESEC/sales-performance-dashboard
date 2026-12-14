"""End-to-end verification tests for synthetic cleaning, SQL views, and acceptance criteria."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"


def load_sqlite_star_schema(conn: sqlite3.Connection) -> None:
    """Load cleaned Star Schema CSVs into SQLite and create mirror views for local verification."""
    for table in [
        "dim_date",
        "dim_product",
        "dim_region",
        "dim_customer_segment",
        "dim_sales_rep",
        "fact_sales",
    ]:
        pd.read_csv(CLEAN_DIR / f"{table}.csv").to_sql(table, conn, if_exists="replace", index=False)

    conn.executescript(
        """
        CREATE VIEW v_sales_kpi_summary AS
        SELECT
            COUNT(DISTINCT f.sales_id) AS total_valid_orders,
            SUM(CASE WHEN f.order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
            SUM(CASE WHEN f.order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
            ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.gross_sales ELSE 0 END), 2) AS total_gross_sales,
            ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.discount_amount ELSE 0 END), 2) AS total_discount,
            ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS total_net_sales
        FROM fact_sales f;

        CREATE VIEW v_monthly_sales_trend AS
        WITH monthly AS (
            SELECT
                d.year_num,
                d.month_num,
                d.year_month,
                COUNT(*) AS total_orders,
                ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS monthly_net_sales
            FROM fact_sales f
            JOIN dim_date d ON f.order_date_key = d.date_key
            GROUP BY d.year_num, d.month_num, d.year_month
        )
        SELECT
            year_num,
            month_num,
            year_month,
            total_orders,
            monthly_net_sales,
            LAG(monthly_net_sales) OVER (ORDER BY year_num, month_num) AS prior_month_net_sales
        FROM monthly
        ORDER BY year_num, month_num;

        CREATE VIEW v_category_performance AS
        SELECT
            p.product_category,
            COUNT(*) AS total_orders,
            ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS total_net_sales,
            RANK() OVER (ORDER BY SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END) DESC) AS sales_rank
        FROM fact_sales f
        JOIN dim_product p ON f.product_id = p.product_id
        GROUP BY p.product_category
        ORDER BY total_net_sales DESC;
        """
    )


def run_tests() -> dict:
    raw_orders = pd.read_csv(RAW_DIR / "raw_sales_orders.csv")
    fact_df = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    quarantined_df = pd.read_csv(CLEAN_DIR / "quarantined_invalid_rows.csv")
    dim_prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    dim_reg = pd.read_csv(CLEAN_DIR / "dim_region.csv")

    with open(REPORTS_DIR / "data_quality_summary.json", encoding="utf-8") as f:
        dq_summary = json.load(f)

    # 1. Row accountability
    assert len(raw_orders) - dq_summary["duplicates_removed"] == len(fact_df) + len(quarantined_df)
    assert fact_df["sales_id"].duplicated().sum() == 0

    # 2. Referential integrity & lifecycle rules
    assert fact_df["product_id"].isin(dim_prod["product_id"]).all()
    assert fact_df["region_id"].isin(dim_reg["region_id"]).all()
    completed = fact_df[fact_df["order_status"] == "Completed"]
    assert (completed["gross_sales"] > 0).all()
    assert (completed["discount_amount"] >= 0).all()
    assert (fact_df["fulfillment_days"].dropna() >= 0).all()
    assert fact_df[fact_df["order_status"].isin(["Pending", "Cancelled"])]["ship_date_key"].isna().all()

    # 3. SQL reconciliation within 0.1%
    clean_net = round(float(completed["net_sales"].sum()), 2)
    with sqlite3.connect(":memory:") as conn:
        load_sqlite_star_schema(conn)
        kpi_sql = pd.read_sql_query("SELECT * FROM v_sales_kpi_summary", conn)
        monthly_sql = pd.read_sql_query("SELECT * FROM v_monthly_sales_trend", conn)
        cat_sql = pd.read_sql_query("SELECT * FROM v_category_performance", conn)

        sql_net = float(kpi_sql.loc[0, "total_net_sales"])
        variance_pct = abs(sql_net - clean_net) / clean_net * 100.0
        assert variance_pct <= 0.1, f"SQL variance {variance_pct:.6f}% > 0.1%"
        assert len(monthly_sql) == 24, f"Expected 24 months, got {len(monthly_sql)}"

        # Cross-check categories against pandas
        cat_pd = (
            completed.merge(dim_prod, on="product_id")
            .groupby("product_category", as_index=False)["net_sales"]
            .sum()
            .sort_values("net_sales", ascending=False)
        )
        assert list(cat_sql["product_category"]) == list(cat_pd["product_category"])

        # Region slicer sum check
        reg_sql = pd.read_sql_query(
            """
            SELECT r.region_name, ROUND(SUM(CASE WHEN f.order_status = 'Completed' THEN f.net_sales ELSE 0 END), 2) AS net_sales
            FROM fact_sales f
            JOIN dim_region r ON f.region_id = r.region_id
            GROUP BY r.region_name
            """,
            conn,
        )
        assert abs(float(reg_sql["net_sales"].sum()) - clean_net) < 0.05

    print("ALL SYNTHETIC VERIFICATION TESTS PASSED!")
    print(f"Completed Net Sales: ${clean_net:,.2f} | SQL Variance: {variance_pct:.6f}% | Months: {len(monthly_sql)}")
    return {"clean_net_sales": clean_net, "variance_pct": variance_pct, "months": len(monthly_sql)}


if __name__ == "__main__":
    run_tests()
