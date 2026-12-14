"""Deterministic synthetic QA batch & raw lookup generator for Sales Performance Dashboard.

Preserves the primary raw dataset `data/raw/sales_100k.csv` untouched while generating:
1. Raw relational lookup tables (`raw_dim_product.csv`, `raw_dim_region.csv`)
2. A 24+ month synthetic QA batch (`data/raw/qa_injected_batch.csv`) with 10 controlled
   data-quality issue types to verify `scripts/clean_data.py` end-to-end.
3. `reports/injected_issues_manifest.csv` logging exact issue counts for reconciliation.
"""

from __future__ import annotations

import uuid
from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RANDOM_SEED = 42
QA_CLEAN_ROWS = 500
QA_DATE_START = "2024-01-01"
QA_DATE_END = "2025-12-31"  # 24 months

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"
PRIMARY_RAW_CSV = RAW_DIR / "sales_100k.csv"


def build_raw_lookups(primary_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract canonical product and region lookups from the primary raw dataset."""
    products = sorted(primary_df["Product_Category"].dropna().astype(str).str.strip().unique())
    raw_dim_product = pd.DataFrame(
        {"product_id": range(1, len(products) + 1), "product_category": products}
    )

    regions = sorted(primary_df["Sales_Region"].dropna().astype(str).str.strip().unique())
    raw_dim_region = pd.DataFrame(
        {"region_id": range(1, len(regions) + 1), "sales_region": regions}
    )
    return raw_dim_product, raw_dim_region


def generate_qa_batch(
    rng: np.random.Generator,
    raw_dim_product: pd.DataFrame,
    raw_dim_region: pd.DataFrame,
) -> tuple[pd.DataFrame, list[dict]]:
    """Generate synthetic orders spanning 24 months and inject 10 controlled QA issues."""
    categories = raw_dim_product["product_category"].tolist()
    valid_product_ids = raw_dim_product["product_id"].tolist()
    valid_region_ids = raw_dim_region["region_id"].tolist()

    date_pool = pd.date_range(QA_DATE_START, QA_DATE_END, freq="D")
    order_dates = rng.choice(date_pool, size=QA_CLEAN_ROWS, replace=True)
    order_dates = pd.to_datetime(order_dates)

    # Seasonal uplift in Q4 (Nov/Dec) and March
    month_series = pd.Series(order_dates).dt.month.to_numpy()
    seasonal_mult = np.where(np.isin(month_series, [3, 11, 12]), 1.15, 1.0)
    base_sales = rng.uniform(120.0, 900.0, size=QA_CLEAN_ROWS) * seasonal_mult
    sales_amount = np.round(np.clip(base_sales, 100.01, 1000.0), 2)
    discount = np.round(rng.uniform(0.0, 50.0, size=QA_CLEAN_ROWS), 2)

    prod_idx = rng.integers(0, len(categories), size=QA_CLEAN_ROWS)
    reg_idx = rng.integers(0, len(valid_region_ids), size=QA_CLEAN_ROWS)
    genders = rng.choice(["Male", "Female", "Other"], size=QA_CLEAN_ROWS, p=[0.34, 0.33, 0.33])
    ages = rng.integers(18, 70, size=QA_CLEAN_ROWS)
    promo_flags = rng.choice(["Y", "N"], size=QA_CLEAN_ROWS, p=[0.4, 0.6])
    ship_lag_days = rng.integers(1, 7, size=QA_CLEAN_ROWS)
    ship_dates = order_dates + pd.to_timedelta(ship_lag_days, unit="D")

    qa_df = pd.DataFrame(
        {
            "Sales_ID": [str(uuid.UUID(int=int(rng.integers(0, 2**63 - 1)))) for _ in range(QA_CLEAN_ROWS)],
            "Product_ID": [valid_product_ids[i] for i in prod_idx],
            "Product_Category": [categories[i] for i in prod_idx],
            "Region_ID": [valid_region_ids[i] for i in reg_idx],
            "Sales_Amount": sales_amount.astype(object),
            "Discount": discount.astype(object),
            "Date_of_Sale": order_dates.strftime("%Y-%m-%d").astype(object),
            "Ship_Date": ship_dates.strftime("%Y-%m-%d").astype(object),
            "Customer_Age": ages.astype(object),
            "Customer_Gender": genders.astype(object),
            "Is_Promo_Applied": promo_flags.astype(object),
            "Order_Status": np.array(["Completed"] * QA_CLEAN_ROWS, dtype=object),
        }
    )

    manifest: list[dict] = []

    # 1. Legitimately empty values (Pending / Cancelled orders must be retained, not flagged as errors)
    legit_idx = list(range(0, 25))
    qa_df.loc[legit_idx[:15], "Order_Status"] = "Pending"
    qa_df.loc[legit_idx[15:], "Order_Status"] = "Cancelled"
    qa_df.loc[legit_idx, "Ship_Date"] = None
    qa_df.loc[legit_idx, "Sales_Amount"] = None
    qa_df.loc[legit_idx, "Discount"] = None
    manifest.append({"source": "qa_injected_batch", "issue": "legitimately_empty_status_rows", "rows_injected": len(legit_idx)})

    # 2. Missing values in non-key demographic fields
    missing_demo_idx = list(range(25, 45))
    qa_df.loc[missing_demo_idx[:10], "Customer_Age"] = None
    qa_df.loc[missing_demo_idx[10:], "Customer_Gender"] = None
    manifest.append({"source": "qa_injected_batch", "issue": "missing_non_key_demographics", "rows_injected": len(missing_demo_idx)})

    # 3. Inconsistent category labels (case, spaces, spelling)
    cat_mess_idx = list(range(45, 63))
    qa_df.loc[45:50, "Product_Category"] = "  movies "
    qa_df.loc[51:56, "Product_Category"] = "TOYS"
    qa_df.loc[57:62, "Product_Category"] = "Elctronics"
    manifest.append({"source": "qa_injected_batch", "issue": "inconsistent_category_labels", "rows_injected": len(cat_mess_idx)})

    # 4. Invalid categorical values
    inv_cat_idx = list(range(63, 71))
    qa_df.loc[63:66, "Product_Category"] = "Unknown_Cat_X"
    qa_df.loc[67:70, "Customer_Gender"] = "InvalidGender"
    manifest.append({"source": "qa_injected_batch", "issue": "invalid_categorical_values", "rows_injected": len(inv_cat_idx)})

    # 5. Incorrect date formats
    bad_date_idx = list(range(71, 86))
    qa_df.loc[71:75, "Date_of_Sale"] = "15/03/2024"
    qa_df.loc[76:80, "Date_of_Sale"] = "2024.05.20"
    qa_df.loc[81:85, "Date_of_Sale"] = "invalid-date"
    manifest.append({"source": "qa_injected_batch", "issue": "incorrect_date_formats", "rows_injected": len(bad_date_idx)})

    # 6. End date earlier than start date (Ship_Date < Date_of_Sale)
    neg_dur_idx = list(range(86, 96))
    for i in neg_dur_idx:
        d = pd.to_datetime(qa_df.loc[i, "Date_of_Sale"])
        qa_df.loc[i, "Ship_Date"] = (d - pd.Timedelta(days=3)).strftime("%Y-%m-%d")
    manifest.append({"source": "qa_injected_batch", "issue": "ship_date_before_order_date", "rows_injected": len(neg_dur_idx)})

    # 7. Impossible numeric values (negative amounts, invalid zeros, extreme age outliers)
    imp_num_idx = list(range(96, 114))
    qa_df.loc[96:100, "Sales_Amount"] = -250.00
    qa_df.loc[101:104, "Sales_Amount"] = 0.00
    qa_df.loc[105:108, "Discount"] = -15.00
    qa_df.loc[109:113, "Customer_Age"] = 180
    manifest.append({"source": "qa_injected_batch", "issue": "impossible_numeric_values", "rows_injected": len(imp_num_idx)})

    # 8. Orphan foreign keys
    orphan_idx = list(range(114, 124))
    qa_df.loc[114:118, "Product_ID"] = 99999
    qa_df.loc[119:123, "Region_ID"] = 999999
    manifest.append({"source": "qa_injected_batch", "issue": "orphan_foreign_keys", "rows_injected": len(orphan_idx)})

    # 9. Inconsistent flag encodings (Y/N/1/0/True/False/yes/no)
    flag_idx = list(range(124, 144))
    mixed_flags = ["true", "False", "1", "0", "yes", "no", "y", "n"]
    for offset, idx in enumerate(flag_idx):
        qa_df.loc[idx, "Is_Promo_Applied"] = mixed_flags[offset % len(mixed_flags)]
    manifest.append({"source": "qa_injected_batch", "issue": "inconsistent_flag_encodings", "rows_injected": len(flag_idx)})

    # 10. Duplicate records (append exact copies of 10 valid rows at the end)
    dup_rows = qa_df.iloc[200:210].copy()
    qa_df = pd.concat([qa_df, dup_rows], ignore_index=True)
    manifest.append({"source": "qa_injected_batch", "issue": "duplicate_records", "rows_injected": len(dup_rows)})

    return qa_df, manifest


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    if not PRIMARY_RAW_CSV.exists():
        raise FileNotFoundError(f"Primary raw CSV not found: {PRIMARY_RAW_CSV}")

    primary_df = pd.read_csv(PRIMARY_RAW_CSV)
    raw_dim_product, raw_dim_region = build_raw_lookups(primary_df)
    raw_dim_product.to_csv(RAW_DIR / "raw_dim_product.csv", index=False)
    raw_dim_region.to_csv(RAW_DIR / "raw_dim_region.csv", index=False)

    rng = np.random.default_rng(RANDOM_SEED)
    qa_df, qa_manifest = generate_qa_batch(rng, raw_dim_product, raw_dim_region)
    qa_df.to_csv(RAW_DIR / "qa_injected_batch.csv", index=False)

    # Also log observed issues in primary raw sales_100k.csv for unified manifest reconciliation
    primary_null_rows = int(primary_df["Sales_Amount"].isna().sum())
    primary_unnamed_cols = 1 if "Unnamed: 0" in primary_df.columns else 0
    full_manifest = [
        {"source": "sales_100k.csv", "issue": "incomplete_null_measure_rows", "rows_injected": primary_null_rows},
        {"source": "sales_100k.csv", "issue": "redundant_index_column", "rows_injected": primary_unnamed_cols},
    ] + qa_manifest

    manifest_df = pd.DataFrame(full_manifest)
    manifest_df.to_csv(REPORTS_DIR / "injected_issues_manifest.csv", index=False)

    print(f"Generated raw lookups: {len(raw_dim_product)} products, {len(raw_dim_region)} regions")
    print(f"Generated QA batch: {len(qa_df)} rows -> {RAW_DIR / 'qa_injected_batch.csv'}")
    print(f"Wrote manifest -> {REPORTS_DIR / 'injected_issues_manifest.csv'}")


if __name__ == "__main__":
    main()
