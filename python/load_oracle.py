"""Batch loader to push star-schema CSVs into Oracle Database using python-oracledb."""

from __future__ import annotations

import os
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STAR_DIR = PROJECT_ROOT / "data" / "star_schema"

LOAD_ORDER = [
    ("dim_date.csv", "DIM_DATE"),
    ("dim_product.csv", "DIM_PRODUCT"),
    ("dim_region.csv", "DIM_REGION"),
    ("dim_customer_segment.csv", "DIM_CUSTOMER_SEGMENT"),
    ("dim_sales_rep.csv", "DIM_SALES_REP"),
    ("fact_sales.csv", "FACT_SALES"),
]


def load_to_oracle() -> None:
    """Connect to Oracle using environment variables and batch-insert star-schema CSVs."""
    try:
        import oracledb  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "Install python-oracledb first: pip install oracledb"
        ) from exc

    user = os.environ.get("ORACLE_USER", "sales_bi")
    password = os.environ.get("ORACLE_PASSWORD", "")
    dsn = os.environ.get("ORACLE_DSN", "localhost:1521/FREEPDB1")
    if not password:
        raise SystemExit("Set ORACLE_PASSWORD (and optionally ORACLE_USER, ORACLE_DSN) before running.")

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        with conn.cursor() as cur:
            for csv_name, table_name in LOAD_ORDER:
                df = pd.read_csv(STAR_DIR / csv_name)
                if table_name == "DIM_DATE":
                    df["full_date"] = pd.to_datetime(df["full_date"]).dt.date
                cols = ", ".join(df.columns)
                binds = ", ".join(f":{i + 1}" for i in range(len(df.columns)))
                sql = f"INSERT INTO {table_name} ({cols}) VALUES ({binds})"
                rows = [tuple(r) for r in df.itertuples(index=False, name=None)]
                for start in range(0, len(rows), 5000):
                    cur.executemany(sql, rows[start : start + 5000])
                conn.commit()
                print(f"Loaded {len(rows):,} rows into {table_name}")


if __name__ == "__main__":
    load_to_oracle()
