"""Data cleaning and Star Schema builder for synthetic Sales Performance Dashboard.

Reads interconnected raw CSVs from `data/raw/`:
- raw_products.csv, raw_regions.csv, raw_customer_segments.csv, raw_sales_reps.csv, raw_sales_orders.csv

Enforces all 10 data-quality rules without silent deletions, retains legitimately empty
Pending/Cancelled orders, writes cleaned Star Schema CSVs to `data/clean/` (and synced
copies to `data/cleaned/` and `data/star_schema/`), and logs every rule applied to
`reports/data_quality_log.csv` + `reports/data_quality_summary.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
CLEANED_LEGACY_DIR = PROJECT_ROOT / "data" / "cleaned"
STAR_LEGACY_DIR = PROJECT_ROOT / "data" / "star_schema"
REPORTS_DIR = PROJECT_ROOT / "reports"

CATEGORY_TYPO_MAP = {
    "electronics": "Electronics",
    "electrnics": "Electronics",
    "home & kitchen": "Home & Kitchen",
    "home & ktchen": "Home & Kitchen",
    "apparel": "Apparel",
    "sports & outdoors": "Sports & Outdoors",
    "beauty & personal care": "Beauty & Personal Care",
    "books & media": "Books & Media",
    "toys & games": "Toys & Games",
    "office supplies": "Office Supplies",
}


def standardize_flag(val: object) -> object:
    if pd.isna(val):
        return None
    s = str(val).strip().lower()
    if s in {"y", "yes", "1", "true"}:
        return 1
    if s in {"n", "no", "0", "false"}:
        return 0
    return None


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Remove old sidecar file if present
    old_qa = CLEAN_DIR / "qa_cleaned_batch.csv"
    if old_qa.exists():
        old_qa.unlink()

    dim_product = pd.read_csv(RAW_DIR / "raw_products.csv")
    dim_region = pd.read_csv(RAW_DIR / "raw_regions.csv")
    dim_segment = pd.read_csv(RAW_DIR / "raw_customer_segments.csv")
    dim_rep = pd.read_csv(RAW_DIR / "raw_sales_reps.csv")
    orders = pd.read_csv(RAW_DIR / "raw_sales_orders.csv")

    raw_row_count = int(len(orders))
    valid_product_ids = set(dim_product["product_id"])
    valid_region_ids = set(dim_region["region_id"])
    valid_segment_ids = set(dim_segment["segment_id"])
    valid_rep_ids = set(dim_rep["rep_id"])
    canonical_categories = set(dim_product["product_category"])
    canonical_channels = set(dim_region["sales_channel"])
    valid_genders = {"Male", "Female", "Other"}

    dq_log: list[dict] = []

    # 1. Deduplicate exact/ID duplicates (rule: keep first by sales_id)
    dup_mask = orders.duplicated(subset=["sales_id"], keep="first")
    dup_count = int(dup_mask.sum())
    orders = orders[~dup_mask].copy()
    dq_log.append(
        {
            "issue": "duplicate_records",
            "rule_applied": "Deduplicate by sales_id keeping first occurrence",
            "rows_affected": dup_count,
        }
    )

    # 2. Legitimately empty Pending/Cancelled orders (retained without error)
    legit_mask = orders["order_status"].isin(["Pending", "Cancelled"])
    legit_count = int(legit_mask.sum())
    dq_log.append(
        {
            "issue": "legitimately_empty_status_rows",
            "rule_applied": "Retain Pending/Cancelled rows with NULL ship_date and net_sales (never imputed as 0)",
            "rows_affected": legit_count,
        }
    )

    # 3. Missing values in non-key demographics
    missing_demo_mask = orders["customer_age"].isna() | orders["customer_gender"].isna()
    missing_demo_count = int(missing_demo_mask.sum())
    orders["customer_gender"] = orders["customer_gender"].fillna("Unknown")
    dq_log.append(
        {
            "issue": "missing_non_key_demographics",
            "rule_applied": "Fill missing customer_gender with Unknown; keep missing customer_age as NaN (separate from 0)",
            "rows_affected": missing_demo_count,
        }
    )

    # 4. Inconsistent category labels (whitespace, case, typos)
    raw_cat = orders["product_category"].astype(str)
    trimmed_cat = raw_cat.str.strip()
    cleaned_cat = trimmed_cat.str.lower().map(CATEGORY_TYPO_MAP).fillna(trimmed_cat)
    inconsistent_cat_count = int((raw_cat != cleaned_cat).sum())
    orders["product_category"] = cleaned_cat
    dq_log.append(
        {
            "issue": "inconsistent_category_labels",
            "rule_applied": "Trim whitespace, normalize case, and fix typos (e.g. Electrnics -> Electronics)",
            "rows_affected": inconsistent_cat_count,
        }
    )

    # 5. Invalid categorical values
    inv_cat_mask = (~orders["product_category"].isin(canonical_categories)) | (
        ~orders["sales_channel"].isin(canonical_channels)
    )
    inv_cat_count = int(inv_cat_mask.sum())
    dq_log.append(
        {
            "issue": "invalid_categorical_values",
            "rule_applied": "Quarantine rows with invalid product_category or sales_channel",
            "rows_affected": inv_cat_count,
        }
    )

    # 6. Incorrect date formats (explicitly handle YYYY-MM-DD, DD/MM/YYYY, YYYY.MM.DD)
    order_str = orders["order_date"].astype("string").str.strip()
    iso_mask = order_str.str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)
    bad_date_count = int((~iso_mask).sum())
    parsed_order_dt = pd.to_datetime(order_str.where(iso_mask), format="%Y-%m-%d", errors="coerce")
    dmy_mask = order_str.str.match(r"^\d{2}/\d{2}/\d{4}$", na=False)
    parsed_order_dt = parsed_order_dt.fillna(
        pd.to_datetime(order_str.where(dmy_mask), format="%d/%m/%Y", errors="coerce")
    )
    dot_mask = order_str.str.match(r"^\d{4}\.\d{2}\.\d{2}$", na=False)
    parsed_order_dt = parsed_order_dt.fillna(
        pd.to_datetime(order_str.where(dot_mask), format="%Y.%m.%d", errors="coerce")
    )
    parsed_ship_dt = pd.to_datetime(orders["ship_date"], format="%Y-%m-%d", errors="coerce")
    orders["parsed_order_dt"] = parsed_order_dt
    orders["parsed_ship_dt"] = parsed_ship_dt
    dq_log.append(
        {
            "issue": "incorrect_date_formats",
            "rule_applied": "Parse mixed formats to ISO YYYY-MM-DD; quarantine unparseable order_date strings",
            "rows_affected": bad_date_count,
        }
    )

    # 7. Ship date earlier than order date (negative duration)
    neg_dur_mask = (
        orders["parsed_ship_dt"].notna()
        & orders["parsed_order_dt"].notna()
        & (orders["parsed_ship_dt"] < orders["parsed_order_dt"])
    )
    neg_dur_count = int(neg_dur_mask.sum())
    orders.loc[neg_dur_mask, "parsed_ship_dt"] = pd.NaT
    dq_log.append(
        {
            "issue": "ship_date_before_order_date",
            "rule_applied": "Clear invalid ship_date earlier than order_date to NULL",
            "rows_affected": neg_dur_count,
        }
    )

    # 8. Impossible numeric values
    gross_num = pd.to_numeric(orders["gross_sales"], errors="coerce")
    disc_num = pd.to_numeric(orders["discount_amount"], errors="coerce")
    age_num = pd.to_numeric(orders["customer_age"], errors="coerce")
    imp_num_mask = (
        ((orders["order_status"].isin(["Completed", "Returned"])) & (gross_num <= 0))
        | ((orders["order_status"] != "Cancelled") & (disc_num < 0))
        | (age_num.notna() & ((age_num < 18) | (age_num > 120)))
    )
    imp_num_count = int(imp_num_mask.sum())
    orders.loc[age_num.notna() & ((age_num < 18) | (age_num > 120)), "customer_age"] = np.nan
    dq_log.append(
        {
            "issue": "impossible_numeric_values",
            "rule_applied": "Quarantine negative/zero fulfilled gross_sales and negative discounts; null out-of-range age",
            "rows_affected": imp_num_count,
        }
    )

    # 9. Orphan foreign keys
    orphan_mask = (
        (~orders["product_id"].isin(valid_product_ids))
        | (~orders["region_id"].isin(valid_region_ids))
        | (~orders["segment_id"].isin(valid_segment_ids))
        | (~orders["rep_id"].isin(valid_rep_ids))
    )
    orphan_count = int(orphan_mask.sum())
    dq_log.append(
        {
            "issue": "orphan_foreign_keys",
            "rule_applied": "Quarantine rows failing parent referential integrity (product_id/region_id/segment_id/rep_id)",
            "rows_affected": orphan_count,
        }
    )

    # 10. Inconsistent flag encodings
    non_canonical_flag = ~orders["is_promo_applied"].astype(str).isin(["Y", "N"])
    flag_fixed_count = int(non_canonical_flag.sum())
    orders["is_promo_applied"] = orders["is_promo_applied"].apply(standardize_flag)
    dq_log.append(
        {
            "issue": "inconsistent_flag_encodings",
            "rule_applied": "Standardize Y/N/1/0/True/False/yes/no to binary 1/0",
            "rows_affected": flag_fixed_count,
        }
    )

    # Exclude hard-invalid rows to quarantine file (retaining valid Pending & Cancelled!)
    exclude_mask = (
        inv_cat_mask
        | orders["parsed_order_dt"].isna()
        | ((orders["order_status"].isin(["Completed", "Returned"])) & ((gross_num <= 0) | (disc_num < 0)))
        | ((orders["order_status"] == "Pending") & (disc_num < 0))
        | orphan_mask
    )

    quarantined = orders[exclude_mask].drop(columns=["parsed_order_dt", "parsed_ship_dt"]).copy()
    clean_orders = orders[~exclude_mask].copy()

    # Derive fulfillment_days and date keys
    clean_orders["order_date"] = clean_orders["parsed_order_dt"].dt.strftime("%Y-%m-%d")
    clean_orders["order_date_key"] = clean_orders["parsed_order_dt"].dt.strftime("%Y%m%d").astype(int)
    clean_orders["ship_date"] = clean_orders["parsed_ship_dt"].dt.strftime("%Y-%m-%d")
    clean_orders["ship_date_key"] = (
        clean_orders["parsed_ship_dt"].dt.strftime("%Y%m%d").astype("Float64").astype("Int64")
    )
    clean_orders["fulfillment_days"] = (
        (clean_orders["parsed_ship_dt"] - clean_orders["parsed_order_dt"]).dt.days.astype("Int64")
    )

    # Build role-playing DIM_DATE covering every order_date and ship_date
    all_valid_dates = pd.Series(
        pd.concat([clean_orders["parsed_order_dt"], clean_orders["parsed_ship_dt"]]).dropna().unique()
    ).sort_values()
    dim_date = pd.DataFrame({"full_date": all_valid_dates.dt.strftime("%Y-%m-%d")})
    dim_date["date_key"] = all_valid_dates.dt.strftime("%Y%m%d").astype(int)
    dim_date["year_num"] = all_valid_dates.dt.year
    dim_date["quarter_num"] = all_valid_dates.dt.quarter
    dim_date["month_num"] = all_valid_dates.dt.month
    dim_date["month_name"] = all_valid_dates.dt.strftime("%b")
    dim_date["year_month"] = all_valid_dates.dt.strftime("%Y-%m")
    dim_date["day_of_week"] = all_valid_dates.dt.strftime("%A")
    dim_date["is_weekend"] = all_valid_dates.dt.dayofweek.isin([5, 6]).astype(int)
    dim_date = dim_date[
        ["date_key", "full_date", "year_num", "quarter_num", "month_num", "month_name", "year_month", "day_of_week", "is_weekend"]
    ].reset_index(drop=True)

    fact_sales = clean_orders[
        [
            "sales_id",
            "order_date_key",
            "ship_date_key",
            "product_id",
            "region_id",
            "segment_id",
            "rep_id",
            "quantity",
            "unit_price",
            "gross_sales",
            "discount_amount",
            "net_sales",
            "fulfillment_days",
            "is_promo_applied",
            "order_status",
        ]
    ].copy()

    # Denormalized clean flat file for convenience / inspection
    sales_cleaned = (
        clean_orders.drop(columns=["parsed_order_dt", "parsed_ship_dt"])
        .merge(dim_product[["product_id", "sub_category", "product_name", "unit_cost"]], on="product_id", how="left")
        .merge(dim_region[["region_id", "region_name", "state_or_city"]], on="region_id", how="left")
        .merge(dim_segment[["segment_id", "segment_name", "age_group"]], on="segment_id", how="left")
        .merge(dim_rep[["rep_id", "sales_representative", "rep_tier"]], on="rep_id", how="left")
    )

    star_outputs = {
        "dim_date.csv": dim_date,
        "dim_product.csv": dim_product,
        "dim_region.csv": dim_region,
        "dim_customer_segment.csv": dim_segment,
        "dim_sales_rep.csv": dim_rep,
        "fact_sales.csv": fact_sales,
    }
    for target_dir in (CLEAN_DIR, STAR_LEGACY_DIR):
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname, frame in star_outputs.items():
            frame.to_csv(target_dir / fname, index=False)

    for target_dir in (CLEAN_DIR, CLEANED_LEGACY_DIR):
        target_dir.mkdir(parents=True, exist_ok=True)
        sales_cleaned.to_csv(target_dir / "sales_cleaned.csv", index=False)
        quarantined.to_csv(target_dir / "quarantined_invalid_rows.csv", index=False)

    pd.DataFrame(dq_log).to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    completed_df = fact_sales[fact_sales["order_status"] == "Completed"]
    summary = {
        "raw_row_count": raw_row_count,
        "deduplicated_row_count": int(len(orders)),
        "clean_row_count": int(len(fact_sales)),
        "quarantined_excluded_count": int(len(quarantined)),
        "retained_pending_cancelled_count": legit_count,
        "duplicates_removed": dup_count,
        "completed_orders": int(len(completed_df)),
        "completed_gross_sales": round(float(completed_df["gross_sales"].sum()), 2),
        "completed_net_sales": round(float(completed_df["net_sales"].sum()), 2),
        "completed_discount": round(float(completed_df["discount_amount"].sum()), 2),
        "status_breakdown": fact_sales["order_status"].value_counts().to_dict(),
    }
    with open(REPORTS_DIR / "data_quality_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Synthetic cleaning completed:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
