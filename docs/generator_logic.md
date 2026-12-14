# Dataset Design, Public Benchmarks & Generator Logic

## 1. Public Dataset Benchmark Search (Section 3a)

| # | Dataset Name | Source | Direct Download Link | License | Record Count | Key Columns | Suitability |
|---|---|---|---|---|---:|---|---|
| 1 | **Online Retail Dataset** | UCI Machine Learning Repository | `not verified` (landing page `archive.ics.uci.edu` via search redirect) | `CC BY 4.0` | `541,909` instances | `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country` | High for UK B2B/retail basket & cancellation analysis; lacks discount & demographic columns. |
| 2 | **Brazilian E-Commerce Public Dataset by Olist** | Kaggle | `not verified` (requires Kaggle API/auth) | `CC BY-NC-SA 4.0` | `~99,441` orders (9 CSV tables) | `order_id`, `customer_id`, `order_status`, `order_purchase_timestamp`, `price`, `freight_value`, `payment_value`, `product_category_name`, `review_score` | Very high for multi-table Star Schema & logistics; requires joining 9 tables and translating Portuguese categories. |
| 3 | **Sample - Superstore Sales Dataset** | Kaggle / Tableau Sample Mirrors | `not verified` (mirror-dependent) | `not verified` (mirrors list `CC0` / `ODbL` / educational sample) | `~9,994` rows | `Row ID`, `Order ID`, `Order Date`, `Ship Date`, `Ship Mode`, `Segment`, `Region`, `Category`, `Sub-Category`, `Sales`, `Quantity`, `Discount`, `Profit` | Good for classic Power BI demos; small row count (`<10k`) and no automated QA anomalies. |

---

## 2. Primary Dataset & Synthetic QA Strategy (Section 3b–3d)
* **Primary Dataset (`data/raw/sales_100k.csv`):** Retained untouched (`100,000` rows, `2024-01-01` to `2024-09-10`, `$49,515,372.53` raw gross sales) so that all existing Oracle FreeSQL views, Power BI `.pbix` visuals, and project documentation remain 100% consistent.
  * *Observed Drivers & Noise in `sales_100k.csv`:* Uniform `Sales_Amount` (`$100.01–$1,000.00`), uniform `Discount` (`$0.00–$50.00`), 24 product categories, `38,107` Faker-style city names, `10,000` rows (`10.0%`) missing all 4 monetary/demographic fields simultaneously, and a partial September window (`Sep 1–10`).
* **Synthetic QA Batch (`scripts/generate_data.py`):** Uses a fixed seed (`RANDOM_SEED = 42`) to emit normalized raw lookup CSVs (`raw_dim_product.csv`, `raw_dim_region.csv`) and a 24-month (`2024-01-01` to `2025-12-31`) synthetic QA test batch (`data/raw/qa_injected_batch.csv`, `510` rows total) with **10 controlled data-quality issue types**:
  1. Legitimately empty status rows (`Pending`/`Cancelled` without `Ship_Date` or `Sales_Amount`)
  2. Missing values in non-key demographic fields (`Customer_Age`, `Customer_Gender`)
  3. Inconsistent category labels (`"  movies "`, `"TOYS"`, `"Elctronics"`)
  4. Invalid categorical values (`"Unknown_Cat_X"`, `"InvalidGender"`)
  5. Incorrect date formats (`"15/03/2024"`, `"2024.05.20"`, `"invalid-date"`)
  6. Ship date earlier than order date (`Ship_Date < Date_of_Sale`)
  7. Impossible numeric values (negative `Sales_Amount`, zero `Sales_Amount` on completed orders, negative `Discount`, `Customer_Age = 180`)
  8. Orphan foreign keys (`Product_ID = 99999`, `Region_ID = 999999`)
  9. Inconsistent flag encodings (`true`, `False`, `1`, `0`, `yes`, `no`, `Y`, `N`)
  10. Exact duplicate records (`10` rows appended)
* All injected counts are written to `reports/injected_issues_manifest.csv` for automated reconciliation against `reports/data_quality_log.csv`.
