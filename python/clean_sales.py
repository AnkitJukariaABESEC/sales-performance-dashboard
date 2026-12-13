"""Data cleaning, validation, and star-schema generation for Sales Performance Dashboard."""

from __future__ import annotations

import json
from pathlib import Path
import re
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "sales_100k.csv"
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"
STAR_DIR = PROJECT_ROOT / "data" / "star_schema"
DOCS_DIR = PROJECT_ROOT / "docs"

REGION_PREFIXES = ("North", "South", "East", "West", "Lake", "Port", "New")


def extract_region_group(region_name: str) -> str:
    """Group Faker-style city/region names into clean geographic buckets for slicing."""
    if not isinstance(region_name, str) or not region_name.strip():
        return "Unknown"
    first_word = region_name.strip().split()[0]
    if first_word in REGION_PREFIXES:
        return first_word
    return "Other"


def assign_age_group(age: float) -> str:
    """Bucket numeric customer age into standard demographic bands."""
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


def clean_and_build_star_schema(
    raw_path: Path = RAW_CSV,
    cleaned_dir: Path = CLEANED_DIR,
    star_dir: Path = STAR_DIR,
) -> dict:
    """Load raw sales CSV, run quality checks, export cleaned and star-schema CSVs."""
    cleaned_dir.mkdir(parents=True, exist_ok=True)
    star_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(raw_path)
    raw_row_count = int(len(raw_df))
    raw_total_sales = round(float(raw_df["Sales_Amount"].sum(skipna=True)), 2)
    raw_total_discount = round(float(raw_df["Discount"].sum(skipna=True)), 2)

    # Drop unnamed CSV index column if present
    working_df = raw_df.copy()
    if "Unnamed: 0" in working_df.columns:
        working_df = working_df.drop(columns=["Unnamed: 0"])

    # Trim whitespace on string columns
    str_cols = [
        "Sales_ID",
        "Product_Category",
        "Sales_Region",
        "Date_of_Sale",
        "Customer_Gender",
        "Sales_Representative",
    ]
    for col in str_cols:
        working_df[col] = working_df[col].astype("string").str.strip()

    # Key test case 1: Null & duplicate detection
    null_counts_by_col = {col: int(working_df[col].isna().sum()) for col in working_df.columns}
    duplicate_full_rows = int(working_df.duplicated().sum())
    duplicate_sales_ids = int(working_df["Sales_ID"].duplicated().sum())
    if duplicate_sales_ids > 0:
        working_df = working_df.drop_duplicates(subset=["Sales_ID"], keep="first")

    # Key test case 2: Date format validation
    iso_date_mask = working_df["Date_of_Sale"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)
    parsed_dates = pd.to_datetime(working_df["Date_of_Sale"], errors="coerce", format="%Y-%m-%d")
    invalid_date_count = int(parsed_dates.isna().sum())
    non_iso_format_count = int((~iso_date_mask).sum())
    working_df["Parsed_Date"] = parsed_dates

    # Key test case 3: Negative amounts & invalid discounts
    negative_sales_count = int((working_df["Sales_Amount"] < 0).sum())
    zero_sales_count = int((working_df["Sales_Amount"] == 0).sum())
    negative_discount_count = int((working_df["Discount"] < 0).sum())
    discount_gt_sales_count = int((working_df["Discount"] > working_df["Sales_Amount"]).sum())
    negative_age_count = int((working_df["Customer_Age"] < 0).sum())

    # Quarantine rows with missing critical transactional measures or invalid dates/amounts
    invalid_mask = (
        working_df["Sales_ID"].isna()
        | working_df["Product_Category"].isna()
        | working_df["Sales_Region"].isna()
        | working_df["Parsed_Date"].isna()
        | working_df["Sales_Amount"].isna()
        | (working_df["Sales_Amount"] <= 0)
        | (working_df["Discount"] < 0)
    )

    quarantined_df = working_df[invalid_mask].drop(columns=["Parsed_Date"]).copy()
    clean_df = working_df[~invalid_mask].copy()

    # Fill/standardize non-critical attributes if any remained null (0 expected after above)
    clean_df["Discount"] = clean_df["Discount"].fillna(0.0).round(2)
    clean_df["Sales_Amount"] = clean_df["Sales_Amount"].round(2)
    clean_df["Net_Sales"] = (clean_df["Sales_Amount"] - clean_df["Discount"]).round(2)
    clean_df["Customer_Age"] = clean_df["Customer_Age"].astype(int)
    clean_df["Customer_Gender"] = clean_df["Customer_Gender"].fillna("Unknown")
    clean_df["Region_Group"] = clean_df["Sales_Region"].apply(extract_region_group)
    clean_df["Age_Group"] = clean_df["Customer_Age"].apply(assign_age_group)
    clean_df["Date_of_Sale"] = clean_df["Parsed_Date"].dt.strftime("%Y-%m-%d")

    # Export cleaned flat table & quarantined rows
    quarantined_path = cleaned_dir / "quarantined_null_rows.csv"
    cleaned_path = cleaned_dir / "sales_cleaned.csv"
    quarantined_df.to_csv(quarantined_path, index=False)
    clean_df.drop(columns=["Parsed_Date"]).to_csv(cleaned_path, index=False)

    # Build Star Schema Dimensions & Fact Table
    # 1. dim_date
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

    # 2. dim_product
    dim_product = (
        pd.DataFrame({"product_category": sorted(clean_df["Product_Category"].unique())})
        .reset_index(drop=True)
    )
    dim_product["product_id"] = dim_product.index + 1
    dim_product = dim_product[["product_id", "product_category"]]

    # 3. dim_region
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

    # 4. dim_customer_segment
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

    # 5. dim_sales_rep
    dim_rep = (
        pd.DataFrame({"sales_representative": sorted(clean_df["Sales_Representative"].unique())})
        .reset_index(drop=True)
    )
    dim_rep["rep_id"] = dim_rep.index + 1
    dim_rep = dim_rep[["rep_id", "sales_representative"]]

    # 6. fact_sales
    fact_df = clean_df.copy()
    fact_df["date_key"] = fact_df["Parsed_Date"].dt.strftime("%Y%m%d").astype(int)
    fact_df = fact_df.merge(
        dim_product, left_on="Product_Category", right_on="product_category", how="left"
    )
    fact_df = fact_df.merge(
        dim_region,
        left_on=["Sales_Region", "Region_Group"],
        right_on=["sales_region", "region_group"],
        how="left",
    )
    fact_df = fact_df.merge(
        dim_segment,
        left_on=["Customer_Gender", "Age_Group"],
        right_on=["customer_gender", "age_group"],
        how="left",
    )
    fact_df = fact_df.merge(
        dim_rep, left_on="Sales_Representative", right_on="sales_representative", how="left"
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

    # Save Star Schema CSVs
    dim_date.to_csv(star_dir / "dim_date.csv", index=False)
    dim_product.to_csv(star_dir / "dim_product.csv", index=False)
    dim_region.to_csv(star_dir / "dim_region.csv", index=False)
    dim_segment.to_csv(star_dir / "dim_customer_segment.csv", index=False)
    dim_rep.to_csv(star_dir / "dim_sales_rep.csv", index=False)
    fact_sales.to_csv(star_dir / "fact_sales.csv", index=False)

    clean_row_count = int(len(fact_sales))
    quarantined_row_count = int(len(quarantined_df))
    clean_total_sales = round(float(fact_sales["sales_amount"].sum()), 2)
    clean_total_discount = round(float(fact_sales["discount_amount"].sum()), 2)
    clean_total_net_sales = round(float(fact_sales["net_sales"].sum()), 2)
    sales_diff_pct = (
        abs(clean_total_sales - raw_total_sales) / raw_total_sales * 100.0
        if raw_total_sales
        else 0.0
    )

    summary = {
        "raw_row_count": raw_row_count,
        "clean_row_count": clean_row_count,
        "quarantined_row_count": quarantined_row_count,
        "raw_total_sales": raw_total_sales,
        "clean_total_sales": clean_total_sales,
        "sales_diff_pct": round(sales_diff_pct, 6),
        "raw_total_discount": raw_total_discount,
        "clean_total_discount": clean_total_discount,
        "clean_total_net_sales": clean_total_net_sales,
        "null_counts_by_col": null_counts_by_col,
        "duplicate_full_rows": duplicate_full_rows,
        "duplicate_sales_ids": duplicate_sales_ids,
        "invalid_date_count": invalid_date_count,
        "non_iso_format_count": non_iso_format_count,
        "negative_sales_count": negative_sales_count,
        "zero_sales_count": zero_sales_count,
        "negative_discount_count": negative_discount_count,
        "discount_gt_sales_count": discount_gt_sales_count,
        "negative_age_count": negative_age_count,
        "date_min": str(dim_date["full_date"].min()),
        "date_max": str(dim_date["full_date"].max()),
        "dimension_counts": {
            "dim_date": int(len(dim_date)),
            "dim_product": int(len(dim_product)),
            "dim_region": int(len(dim_region)),
            "dim_customer_segment": int(len(dim_segment)),
            "dim_sales_rep": int(len(dim_rep)),
            "fact_sales": int(len(fact_sales)),
        },
    }

    with open(cleaned_dir / "reconciliation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    result = clean_and_build_star_schema()
    print(json.dumps(result, indent=2))
