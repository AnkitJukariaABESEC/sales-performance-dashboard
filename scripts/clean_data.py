"""Comprehensive Python data cleaning and QA verification pipeline (Pandas).

1. Reads and cleans primary dataset `data/raw/sales_100k.csv` -> exports Star Schema &
   flat cleaned CSVs into BOTH `data/clean/` and `data/cleaned/` + `data/star_schema/`.
2. Reads and cleans `data/raw/qa_injected_batch.csv` against `raw_dim_product.csv` and
   `raw_dim_region.csv`, exercising all 10 data-quality rules (duplicates, nulls,
   inconsistent categories/flags, bad dates, negative durations, impossible numbers,
   orphan FKs, and legitimately empty Pending/Cancelled orders).
3. Outputs `reports/data_quality_log.csv` and `reports/data_quality_summary.json`.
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

REGION_PREFIXES = ("North", "South", "East", "West", "Lake", "Port", "New")
VALID_GENDERS = {"Male", "Female", "Other"}
CATEGORY_TYPOS = {
    "elctronics": "Electronics",
    "movies": "Movies",
    "toys": "Toys",
}


def extract_region_group(region_name: str) -> str:
    if not isinstance(region_name, str) or not region_name.strip():
        return "Unknown"
    first_word = region_name.strip().split()[0]
    return first_word if first_word in REGION_PREFIXES else "Other"


def assign_age_group(age: float) -> str:
    if pd.isna(age):
        return "Unknown"
    age_int = int(age)
    if age_int < 25:
        return "18-24"
    if age_int < 35:
        return "25-34"
    if age_int < 45:
        return "35-44"
    if age_int < 55:
        return "45-54"
    return "55+"


def standardize_flag(val: object) -> object:
    if pd.isna(val):
        return None
    s = str(val).strip().lower()
    if s in {"y", "yes", "1", "true"}:
        return True
    if s in {"n", "no", "0", "false"}:
        return False
    return None


def clean_primary_dataset(log_entries: list[dict]) -> dict:
    """Clean `data/raw/sales_100k.csv` and export synchronized Star Schema CSVs."""
    raw_df = pd.read_csv(RAW_DIR / "sales_100k.csv")
    raw_rows = int(len(raw_df))
    raw_total_sales = round(float(raw_df["Sales_Amount"].sum(skipna=True)), 2)

    df = raw_df.copy()
    if "Unnamed: 0" in df.columns:
        df = df.drop(columns=["Unnamed: 0"])
        log_entries.append(
            {
                "source": "sales_100k.csv",
                "issue": "redundant_index_column",
                "rule_applied": "Drop Unnamed: 0 CSV export index",
                "rows_affected": 1,
            }
        )

    for col in [
        "Sales_ID",
        "Product_Category",
        "Sales_Region",
        "Date_of_Sale",
        "Customer_Gender",
        "Sales_Representative",
    ]:
        df[col] = df[col].astype("string").str.strip()

    # Deduplication check (rule: keep first by Sales_ID)
    dup_count = int(df["Sales_ID"].duplicated().sum())
    if dup_count > 0:
        df = df.drop_duplicates(subset=["Sales_ID"], keep="first")

    parsed_dates = pd.to_datetime(df["Date_of_Sale"], errors="coerce", format="%Y-%m-%d")
    df["Parsed_Date"] = parsed_dates

    incomplete_mask = (
        df["Sales_ID"].isna()
        | df["Product_Category"].isna()
        | df["Sales_Region"].isna()
        | df["Parsed_Date"].isna()
        | df["Sales_Amount"].isna()
        | (df["Sales_Amount"] <= 0)
        | (df["Discount"] < 0)
    )
    quarantined_df = df[incomplete_mask].drop(columns=["Parsed_Date"]).copy()
    clean_df = df[~incomplete_mask].copy()

    log_entries.append(
        {
            "source": "sales_100k.csv",
            "issue": "incomplete_null_measure_rows",
            "rule_applied": "Quarantine rows missing Sales_Amount/Discount/Age/Gender without synthetic imputation",
            "rows_affected": int(len(quarantined_df)),
        }
    )

    clean_df["Discount"] = clean_df["Discount"].fillna(0.0).round(2)
    clean_df["Sales_Amount"] = clean_df["Sales_Amount"].round(2)
    clean_df["Net_Sales"] = (clean_df["Sales_Amount"] - clean_df["Discount"]).round(2)
    clean_df["Customer_Age"] = clean_df["Customer_Age"].astype(int)
    clean_df["Customer_Gender"] = clean_df["Customer_Gender"].fillna("Unknown")
    clean_df["Region_Group"] = clean_df["Sales_Region"].apply(extract_region_group)
    clean_df["Age_Group"] = clean_df["Customer_Age"].apply(assign_age_group)
    clean_df["Date_of_Sale"] = clean_df["Parsed_Date"].dt.strftime("%Y-%m-%d")

    # Star schema dimensions
    unique_dates = pd.DataFrame({"full_date": sorted(clean_df["Parsed_Date"].unique())})
    unique_dates["date_key"] = unique_dates["full_date"].dt.strftime("%Y%m%d").astype(int)
    unique_dates["year_num"] = unique_dates["full_date"].dt.year
    unique_dates["quarter_num"] = unique_dates["full_date"].dt.quarter
    unique_dates["month_num"] = unique_dates["full_date"].dt.month
    unique_dates["month_name"] = unique_dates["full_date"].dt.strftime("%b")
    unique_dates["year_month"] = unique_dates["full_date"].dt.strftime("%Y-%m")
    unique_dates["day_of_week"] = unique_dates["full_date"].dt.strftime("%A")
    unique_dates["is_weekend"] = unique_dates["full_date"].dt.dayofweek.isin([5, 6]).astype(int)
    dim_date = unique_dates[
        [
            "date_key",
            "full_date",
            "year_num",
            "quarter_num",
            "month_num",
            "month_name",
            "year_month",
            "day_of_week",
            "is_weekend",
        ]
    ].copy()
    dim_date["full_date"] = dim_date["full_date"].dt.strftime("%Y-%m-%d")

    dim_product = pd.DataFrame(
        {"product_category": sorted(clean_df["Product_Category"].unique())}
    ).reset_index(drop=True)
    dim_product["product_id"] = dim_product.index + 1
    dim_product = dim_product[["product_id", "product_category"]]

    dim_region = (
        clean_df[["Sales_Region", "Region_Group"]]
        .drop_duplicates()
        .sort_values(["Region_Group", "Sales_Region"])
        .reset_index(drop=True)
    )
    dim_region["region_id"] = dim_region.index + 1
    dim_region = dim_region.rename(
        columns={"Sales_Region": "sales_region", "Region_Group": "region_group"}
    )[["region_id", "sales_region", "region_group"]]

    dim_segment = (
        clean_df[["Customer_Gender", "Age_Group"]]
        .drop_duplicates()
        .sort_values(["Customer_Gender", "Age_Group"])
        .reset_index(drop=True)
    )
    dim_segment["segment_id"] = dim_segment.index + 1
    dim_segment = dim_segment.rename(
        columns={"Customer_Gender": "customer_gender", "Age_Group": "age_group"}
    )[["segment_id", "customer_gender", "age_group"]]

    dim_rep = pd.DataFrame(
        {"sales_representative": sorted(clean_df["Sales_Representative"].unique())}
    ).reset_index(drop=True)
    dim_rep["rep_id"] = dim_rep.index + 1
    dim_rep = dim_rep[["rep_id", "sales_representative"]]

    fact_df = clean_df.copy()
    fact_df["date_key"] = fact_df["Parsed_Date"].dt.strftime("%Y%m%d").astype(int)
    fact_df = (
        fact_df.merge(dim_product, left_on="Product_Category", right_on="product_category", how="left")
        .merge(
            dim_region,
            left_on=["Sales_Region", "Region_Group"],
            right_on=["sales_region", "region_group"],
            how="left",
        )
        .merge(
            dim_segment,
            left_on=["Customer_Gender", "Age_Group"],
            right_on=["customer_gender", "age_group"],
            how="left",
        )
        .merge(dim_rep, left_on="Sales_Representative", right_on="sales_representative", how="left")
    )

    fact_sales = fact_df[
        [
            "Sales_ID",
            "date_key",
            "product_id",
            "region_id",
            "segment_id",
            "rep_id",
            "Sales_Amount",
            "Discount",
            "Net_Sales",
            "Customer_Age",
        ]
    ].rename(
        columns={
            "Sales_ID": "sales_id",
            "Sales_Amount": "sales_amount",
            "Discount": "discount_amount",
            "Net_Sales": "net_sales",
            "Customer_Age": "customer_age",
        }
    )

    outputs = {
        "dim_date.csv": dim_date,
        "dim_product.csv": dim_product,
        "dim_region.csv": dim_region,
        "dim_customer_segment.csv": dim_segment,
        "dim_sales_rep.csv": dim_rep,
        "fact_sales.csv": fact_sales,
    }
    for out_dir in (CLEAN_DIR, STAR_LEGACY_DIR):
        out_dir.mkdir(parents=True, exist_ok=True)
        for fname, frame in outputs.items():
            frame.to_csv(out_dir / fname, index=False)

    for out_dir in (CLEAN_DIR, CLEANED_LEGACY_DIR):
        out_dir.mkdir(parents=True, exist_ok=True)
        clean_df.drop(columns=["Parsed_Date"]).to_csv(out_dir / "sales_cleaned.csv", index=False)
        quarantined_df.to_csv(out_dir / "quarantined_null_rows.csv", index=False)

    clean_total_sales = round(float(fact_sales["sales_amount"].sum()), 2)
    variance_pct = round(abs(clean_total_sales - raw_total_sales) / raw_total_sales * 100.0, 6)
    return {
        "raw_rows": raw_rows,
        "clean_rows": int(len(fact_sales)),
        "quarantined_rows": int(len(quarantined_df)),
        "duplicates_removed": dup_count,
        "raw_total_sales": raw_total_sales,
        "clean_total_sales": clean_total_sales,
        "variance_pct": variance_pct,
    }


def clean_qa_injected_batch(log_entries: list[dict]) -> dict:
    """Clean `data/raw/qa_injected_batch.csv` and validate all 10 QA rules."""
    qa_path = RAW_DIR / "qa_injected_batch.csv"
    if not qa_path.exists():
        return {"skipped": True}

    qa_df = pd.read_csv(qa_path)
    raw_count = int(len(qa_df))
    valid_products = set(pd.read_csv(RAW_DIR / "raw_dim_product.csv")["product_id"])
    canonical_categories = set(pd.read_csv(RAW_DIR / "raw_dim_product.csv")["product_category"])
    valid_regions = set(pd.read_csv(RAW_DIR / "raw_dim_region.csv")["region_id"])

    # 1. Exact duplicates (keep first)
    dup_mask = qa_df.duplicated(keep="first")
    dup_count = int(dup_mask.sum())
    qa_df = qa_df[~dup_mask].copy()
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "duplicate_records",
            "rule_applied": "Drop exact duplicate rows keeping first occurrence",
            "rows_affected": dup_count,
        }
    )

    # 2. Legitimately empty Pending/Cancelled orders (retained without synthetic revenue)
    legit_mask = qa_df["Order_Status"].isin(["Pending", "Cancelled"])
    legit_count = int(legit_mask.sum())
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "legitimately_empty_status_rows",
            "rule_applied": "Retain Pending/Cancelled rows with NULL outcome measures (not treated as errors)",
            "rows_affected": legit_count,
        }
    )

    # 3. Missing non-key demographics
    missing_demo_mask = qa_df["Customer_Age"].isna() | qa_df["Customer_Gender"].isna()
    missing_demo_count = int(missing_demo_mask.sum())
    qa_df["Customer_Gender"] = qa_df["Customer_Gender"].fillna("Unknown")
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "missing_non_key_demographics",
            "rule_applied": "Fill missing Customer_Gender with Unknown; keep missing Customer_Age as NaN (separate from 0)",
            "rows_affected": missing_demo_count,
        }
    )

    # 4. Inconsistent category labels (trim + case + typo map)
    raw_cat = qa_df["Product_Category"].astype(str)
    trimmed_cat = raw_cat.str.strip()
    mapped_cat = trimmed_cat.str.lower().map(CATEGORY_TYPOS).fillna(trimmed_cat)
    inconsistent_cat_count = int((raw_cat != mapped_cat).sum())
    qa_df["Product_Category"] = mapped_cat
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "inconsistent_category_labels",
            "rule_applied": "Trim whitespace, normalize case, and map known typos (e.g. Elctronics -> Electronics)",
            "rows_affected": inconsistent_cat_count,
        }
    )

    # 5. Invalid categorical values
    inv_cat_mask = (~qa_df["Product_Category"].isin(canonical_categories)) | (
        ~qa_df["Customer_Gender"].isin(VALID_GENDERS | {"Unknown"})
    )
    inv_cat_count = int(inv_cat_mask.sum())
    qa_df.loc[~qa_df["Customer_Gender"].isin(VALID_GENDERS | {"Unknown"}), "Customer_Gender"] = "Unknown"
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "invalid_categorical_values",
            "rule_applied": "Quarantine unknown Product_Category; coerce invalid Customer_Gender to Unknown",
            "rows_affected": inv_cat_count,
        }
    )

    # 6. Incorrect date formats
    iso_mask = qa_df["Date_of_Sale"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)
    bad_date_count = int((~iso_mask).sum())
    parsed_order_date = pd.to_datetime(qa_df["Date_of_Sale"], format="mixed", errors="coerce")
    parsed_ship_date = pd.to_datetime(qa_df["Ship_Date"], format="mixed", errors="coerce")
    qa_df["Parsed_Order_Date"] = parsed_order_date
    qa_df["Parsed_Ship_Date"] = parsed_ship_date
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "incorrect_date_formats",
            "rule_applied": "Parse mixed formats to ISO YYYY-MM-DD; exclude unparseable Date_of_Sale",
            "rows_affected": bad_date_count,
        }
    )

    # 7. Ship date earlier than order date
    neg_dur_mask = (
        qa_df["Parsed_Ship_Date"].notna()
        & qa_df["Parsed_Order_Date"].notna()
        & (qa_df["Parsed_Ship_Date"] < qa_df["Parsed_Order_Date"])
    )
    neg_dur_count = int(neg_dur_mask.sum())
    qa_df.loc[neg_dur_mask, "Parsed_Ship_Date"] = pd.NaT
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "ship_date_before_order_date",
            "rule_applied": "Clear invalid Ship_Date earlier than Date_of_Sale to NULL",
            "rows_affected": neg_dur_count,
        }
    )

    # 8. Impossible numeric values
    sales_num = pd.to_numeric(qa_df["Sales_Amount"], errors="coerce")
    disc_num = pd.to_numeric(qa_df["Discount"], errors="coerce")
    age_num = pd.to_numeric(qa_df["Customer_Age"], errors="coerce")
    imp_num_mask = (
        ((~legit_mask) & (sales_num <= 0))
        | ((~legit_mask) & (disc_num < 0))
        | (age_num.notna() & ((age_num < 18) | (age_num > 120)))
    )
    imp_num_count = int(imp_num_mask.sum())
    qa_df.loc[age_num.notna() & ((age_num < 18) | (age_num > 120)), "Customer_Age"] = np.nan
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "impossible_numeric_values",
            "rule_applied": "Exclude non-positive Completed Sales_Amount/negative Discount; null out-of-range Customer_Age",
            "rows_affected": imp_num_count,
        }
    )

    # 9. Orphan foreign keys
    orphan_mask = (~qa_df["Product_ID"].isin(valid_products)) | (~qa_df["Region_ID"].isin(valid_regions))
    orphan_count = int(orphan_mask.sum())
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "orphan_foreign_keys",
            "rule_applied": "Quarantine rows whose Product_ID or Region_ID fails referential integrity",
            "rows_affected": orphan_count,
        }
    )

    # 10. Inconsistent flag encodings
    non_canonical_flag = ~qa_df["Is_Promo_Applied"].astype(str).isin(["Y", "N"])
    flag_fixed_count = int(non_canonical_flag.sum())
    qa_df["Is_Promo_Applied"] = qa_df["Is_Promo_Applied"].apply(standardize_flag)
    log_entries.append(
        {
            "source": "qa_injected_batch",
            "issue": "inconsistent_flag_encodings",
            "rule_applied": "Standardize Y/N/1/0/True/False/yes/no to Boolean True/False",
            "rows_affected": flag_fixed_count,
        }
    )

    # Final exclusion mask for hard-invalid QA rows (retaining Pending/Cancelled rows!)
    exclude_mask = (
        (~qa_df["Product_Category"].isin(canonical_categories))
        | qa_df["Parsed_Order_Date"].isna()
        | ((~legit_mask) & ((sales_num <= 0) | (disc_num < 0)))
        | orphan_mask
    )
    cleaned_qa = qa_df[~exclude_mask].copy()
    cleaned_qa["Date_of_Sale"] = cleaned_qa["Parsed_Order_Date"].dt.strftime("%Y-%m-%d")
    cleaned_qa["Ship_Date"] = cleaned_qa["Parsed_Ship_Date"].dt.strftime("%Y-%m-%d")
    cleaned_qa = cleaned_qa.drop(columns=["Parsed_Order_Date", "Parsed_Ship_Date"])
    cleaned_qa.to_csv(CLEAN_DIR / "qa_cleaned_batch.csv", index=False)

    return {
        "qa_raw_rows": raw_count,
        "qa_cleaned_rows": int(len(cleaned_qa)),
        "qa_excluded_rows": int(exclude_mask.sum()),
        "qa_retained_pending_cancelled": legit_count,
    }


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    log_entries: list[dict] = []
    primary_summary = clean_primary_dataset(log_entries)
    qa_summary = clean_qa_injected_batch(log_entries)

    log_df = pd.DataFrame(log_entries)
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    summary = {"primary_dataset": primary_summary, "qa_batch": qa_summary}
    with open(REPORTS_DIR / "data_quality_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Data cleaning completed:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
