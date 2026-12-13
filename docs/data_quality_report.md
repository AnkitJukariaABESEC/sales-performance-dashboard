# Data Quality Report — Sales Performance Dashboard

**Source File:** `data/raw/sales_100k.csv`  
**Cleaned Fact Table:** `data/star_schema/fact_sales.csv`  
**Quarantined File:** `data/cleaned/quarantined_null_rows.csv`  
**Pipeline Script:** `python/clean_sales.py`

---

## 1. Executive Summary & Reconciliation

| Metric | Raw CSV | Cleaned Output | Variance / Status |
|---|---:|---:|---|
| Total Rows | 100,000 | 90,000 valid + 10,000 quarantined | 100% accounted for |
| Total Gross Sales (`Sales_Amount`) | \$49,515,372.53 | \$49,515,372.53 | **0.000000%** (Passes <= 0.1% threshold) |
| Total Discount (`Discount`) | \$2,242,231.40 | \$2,242,231.40 | **0.000000%** |
| Total Net Sales (`Sales_Amount - Discount`) | N/A (derived) | \$47,273,141.13 | Derived after cleaning |
| Date Coverage | 2024-01-01 to 2024-09-10 | 2024-01-01 to 2024-09-10 | 254 distinct dates |

---

## 2. Key Test Cases & Profiling Results

| Check / Test Case | Count Found | Action Taken | Status |
|---|---:|---|---|
| **Null Values (`Sales_Amount`, `Discount`, `Customer_Age`, `Customer_Gender`)** | 10,000 rows (10.0%) | All 10,000 rows lacked all 4 fields simultaneously. Quarantined to `data/cleaned/quarantined_null_rows.csv` rather than imputing synthetic revenue. | Handled & Verified |
| **Null Values (`Sales_ID`, `Product_Category`, `Sales_Region`, `Date_of_Sale`, `Sales_Representative`)** | 0 rows | No action needed. | Passed |
| **Exact Duplicate Rows** | 0 rows | Verified via `df.duplicated()`. | Passed |
| **Duplicate `Sales_ID` Keys** | 0 rows | Verified primary key uniqueness across all 100,000 rows. | Passed |
| **Negative or Zero `Sales_Amount`** | 0 rows | Filter rule `Sales_Amount <= 0` enforced in pipeline. | Passed |
| **Negative `Discount` or `Discount > Sales_Amount`** | 0 rows | Validation rules enforced (`min = 0.00`, `max = 50.00`). | Passed |
| **Negative `Customer_Age`** | 0 rows | Age range observed: `18` to `69`. | Passed |
| **Date Format Errors (Non-ISO / Unparseable)** | 0 rows | Regex `^\d{4}-\d{2}-\d{2}$` and strict `pd.to_datetime(..., format="%Y-%m-%d")` passed for all 100,000 rows. | Passed |
| **Unnamed Index Column (`Unnamed: 0`)** | 1 column | Dropped redundant CSV export index during normalization. | Handled |

---

## 3. Star Schema Output Counts

| Table | Row Count | Notes |
|---|---:|---|
| `fact_sales` | 90,000 | Clean transactional records |
| `dim_date` | 254 | Calendar dates from `2024-01-01` to `2024-09-10` |
| `dim_product` | 24 | Distinct `Product_Category` values |
| `dim_region` | 35,888 | Distinct city/region names mapped into 8 `region_group` buckets |
| `dim_customer_segment` | 15 | 3 genders x 5 age bands (`18-24`, `25-34`, `35-44`, `45-54`, `55+`) |
| `dim_sales_rep` | 65,370 | Distinct sales representatives |
