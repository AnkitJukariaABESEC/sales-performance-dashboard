"""End-to-end verification tests for cleaning, SQL views, and acceptance criteria."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "sales_100k.csv"
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"
STAR_DIR = PROJECT_ROOT / "data" / "star_schema"


def load_sqlite_star_schema(conn: sqlite3.Connection) -> None:
    """Load star-schema CSVs into SQLite and create analytical views matching Oracle SQL."""
    tables = [
        "dim_date",
        "dim_product",
        "dim_region",
        "dim_customer_segment",
        "dim_sales_rep",
        "fact_sales",
    ]
    for table in tables:
        df = pd.read_csv(STAR_DIR / f"{table}.csv")
        df.to_sql(table, conn, if_exists="replace", index=False)

    conn.executescript(
        """
        CREATE VIEW v_sales_kpi_summary AS
        SELECT
            COUNT(DISTINCT f.sales_id) AS total_orders,
            ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
            ROUND(SUM(f.discount_amount), 2) AS total_discount,
            ROUND(SUM(f.net_sales), 2) AS total_net_sales,
            ROUND(AVG(f.sales_amount), 2) AS avg_order_value,
            ROUND(SUM(f.discount_amount) / NULLIF(SUM(f.sales_amount), 0) * 100.0, 2) AS avg_discount_rate_pct
        FROM fact_sales f;

        CREATE VIEW v_monthly_sales_trend AS
        WITH monthly AS (
            SELECT
                d.year_num,
                d.month_num,
                d.month_name,
                d.year_month,
                COUNT(DISTINCT f.sales_id) AS order_count,
                ROUND(SUM(f.sales_amount), 2) AS monthly_gross_sales,
                ROUND(SUM(f.net_sales), 2) AS monthly_net_sales,
                ROUND(AVG(f.sales_amount), 2) AS avg_order_value
            FROM fact_sales f
            JOIN dim_date d ON f.date_key = d.date_key
            GROUP BY d.year_num, d.month_num, d.month_name, d.year_month
        )
        SELECT
            year_num,
            month_num,
            month_name,
            year_month,
            order_count,
            monthly_gross_sales,
            monthly_net_sales,
            avg_order_value,
            ROUND(SUM(monthly_gross_sales) OVER (ORDER BY year_num, month_num), 2) AS cumulative_gross_sales,
            LAG(monthly_gross_sales) OVER (ORDER BY year_num, month_num) AS prior_month_sales,
            ROUND(
                (monthly_gross_sales - LAG(monthly_gross_sales) OVER (ORDER BY year_num, month_num))
                / NULLIF(LAG(monthly_gross_sales) OVER (ORDER BY year_num, month_num), 0) * 100.0,
                2
            ) AS mom_growth_pct
        FROM monthly
        ORDER BY year_num, month_num;

        CREATE VIEW v_top_10_products AS
        WITH prod_agg AS (
            SELECT
                p.product_id,
                p.product_category,
                COUNT(DISTINCT f.sales_id) AS order_count,
                ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
                ROUND(SUM(f.discount_amount), 2) AS total_discount,
                ROUND(SUM(f.net_sales), 2) AS total_net_sales,
                ROUND(AVG(f.sales_amount), 2) AS avg_order_value
            FROM fact_sales f
            JOIN dim_product p ON f.product_id = p.product_id
            GROUP BY p.product_id, p.product_category
        ),
        ranked AS (
            SELECT
                RANK() OVER (ORDER BY total_gross_sales DESC) AS sales_rank,
                DENSE_RANK() OVER (ORDER BY total_gross_sales DESC) AS sales_dense_rank,
                product_id,
                product_category,
                order_count,
                total_gross_sales,
                total_discount,
                total_net_sales,
                avg_order_value,
                ROUND(total_gross_sales / SUM(total_gross_sales) OVER () * 100.0, 2) AS revenue_share_pct
            FROM prod_agg
        )
        SELECT * FROM ranked WHERE sales_rank <= 10 ORDER BY sales_rank;

        CREATE VIEW v_regional_sales AS
        WITH reg_agg AS (
            SELECT
                r.region_group,
                COUNT(DISTINCT r.region_id) AS distinct_localities,
                COUNT(DISTINCT f.sales_id) AS total_orders,
                ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
                ROUND(SUM(f.net_sales), 2) AS total_net_sales,
                ROUND(AVG(f.sales_amount), 2) AS avg_order_value
            FROM fact_sales f
            JOIN dim_region r ON f.region_id = r.region_id
            GROUP BY r.region_group
        )
        SELECT
            region_group,
            distinct_localities,
            total_orders,
            total_gross_sales,
            total_net_sales,
            avg_order_value,
            ROUND(total_gross_sales / SUM(total_gross_sales) OVER () * 100.0, 2) AS region_share_pct,
            RANK() OVER (ORDER BY total_gross_sales DESC) AS region_rank
        FROM reg_agg
        ORDER BY total_gross_sales DESC;
        """
    )


def run_tests() -> dict:
    """Execute all data-quality, SQL, and acceptance criteria assertions."""
    raw_df = pd.read_csv(RAW_CSV)
    clean_df = pd.read_csv(CLEANED_DIR / "sales_cleaned.csv")
    quarantined_df = pd.read_csv(CLEANED_DIR / "quarantined_null_rows.csv")
    fact_df = pd.read_csv(STAR_DIR / "fact_sales.csv")

    # 1. Row count reconciliation
    assert len(raw_df) == len(clean_df) + len(quarantined_df), "Row count mismatch!"
    assert len(fact_df) == len(clean_df), "Fact table row count mismatch!"

    # 2. Key Test Cases: nulls, duplicates, negative amounts, date formats
    assert fact_df.isna().sum().sum() == 0, "Unexpected nulls in fact_sales!"
    assert fact_df["sales_id"].duplicated().sum() == 0, "Duplicate sales_id in fact_sales!"
    assert (fact_df["sales_amount"] <= 0).sum() == 0, "Non-positive sales_amount found!"
    assert (fact_df["discount_amount"] < 0).sum() == 0, "Negative discount found!"
    assert clean_df["Date_of_Sale"].str.match(r"^\d{4}-\d{2}-\d{2}$").all(), "Invalid date format!"

    # 3. Revenue reconciliation within 0.1%
    raw_total = round(float(raw_df["Sales_Amount"].sum()), 2)
    clean_total = round(float(fact_df["sales_amount"].sum()), 2)
    variance_pct = abs(clean_total - raw_total) / raw_total * 100.0
    assert variance_pct <= 0.1, f"Variance {variance_pct:.4f}% exceeds 0.1%!"

    # 4. SQL view verification in SQLite
    with sqlite3.connect(":memory:") as conn:
        load_sqlite_star_schema(conn)
        kpi_df = pd.read_sql_query("SELECT * FROM v_sales_kpi_summary", conn)
        monthly_sql = pd.read_sql_query("SELECT * FROM v_monthly_sales_trend", conn)
        top10_sql = pd.read_sql_query("SELECT * FROM v_top_10_products", conn)
        region_sql = pd.read_sql_query("SELECT * FROM v_regional_sales", conn)

        # Verify SQL total equals raw CSV within 0.1%
        sql_total = float(kpi_df.loc[0, "total_gross_sales"])
        sql_variance_pct = abs(sql_total - raw_total) / raw_total * 100.0
        assert sql_variance_pct <= 0.1, f"SQL variance {sql_variance_pct:.4f}% exceeds 0.1%!"

        # Cross-check Top 10 products: pandas vs SQL
        top10_pd = (
            clean_df.groupby("Product_Category", as_index=False)["Sales_Amount"]
            .sum()
            .sort_values("Sales_Amount", ascending=False)
            .head(10)
            .reset_index(drop=True)
        )
        assert list(top10_sql["product_category"]) == list(top10_pd["Product_Category"]), (
            "Top 10 product categories mismatch between SQL and pandas!"
        )
        for sql_val, pd_val in zip(top10_sql["total_gross_sales"], top10_pd["Sales_Amount"]):
            assert abs(sql_val - round(pd_val, 2)) < 0.02

        # Cross-check Monthly trend: pandas vs SQL
        clean_df["year_month"] = clean_df["Date_of_Sale"].str.slice(0, 7)
        monthly_pd = (
            clean_df.groupby("year_month", as_index=False)["Sales_Amount"]
            .sum()
            .sort_values("year_month")
            .reset_index(drop=True)
        )
        assert list(monthly_sql["year_month"]) == list(monthly_pd["year_month"]), (
            "Monthly trend months mismatch!"
        )
        for sql_val, pd_val in zip(monthly_sql["monthly_gross_sales"], monthly_pd["Sales_Amount"]):
            assert abs(sql_val - round(pd_val, 2)) < 0.02

        # Region slicer test: sum across all region groups equals total sales & orders
        assert int(region_sql["total_orders"].sum()) == len(fact_df)
        assert abs(float(region_sql["total_gross_sales"].sum()) - clean_total) < 0.05

        # Demographic & Rep queries
        demo_sql = pd.read_sql_query(
            """
            SELECT s.customer_gender, s.age_group,
                   COUNT(DISTINCT f.sales_id) AS order_count,
                   ROUND(SUM(f.sales_amount), 2) AS total_gross_sales,
                   ROUND(AVG(f.sales_amount), 2) AS avg_order_value
            FROM fact_sales f
            JOIN dim_customer_segment s ON f.segment_id = s.segment_id
            GROUP BY s.customer_gender, s.age_group
            ORDER BY total_gross_sales DESC
            """,
            conn,
        )

    analytics_snapshot = {
        "reconciliation": {
            "raw_rows": int(len(raw_df)),
            "clean_rows": int(len(fact_df)),
            "quarantined_rows": int(len(quarantined_df)),
            "raw_total_sales": raw_total,
            "sql_total_sales": sql_total,
            "variance_pct": round(sql_variance_pct, 6),
        },
        "kpi_summary": kpi_df.to_dict(orient="records")[0],
        "monthly_trend": monthly_sql.to_dict(orient="records"),
        "top_10_products": top10_sql.to_dict(orient="records"),
        "regional_sales": region_sql.to_dict(orient="records"),
        "demographic_sales": demo_sql.to_dict(orient="records"),
    }
    print("ALL VERIFICATION TESTS PASSED!")
    print(json.dumps(analytics_snapshot, indent=2))
    return analytics_snapshot


if __name__ == "__main__":
    run_tests()
