# Synthetic Dataset Generator Logic & Benchmarks (`scripts/generate_data.py`)

## 1. Public Dataset Benchmark Search (Section 3a)

| # | Dataset Name | Source | Direct Download Link | License | Record Count | Key Columns | Suitability |
|---|---|---|---|---|---:|---|---|
| 1 | **Online Retail Dataset** | UCI Machine Learning Repository | `not verified` (landing page `archive.ics.uci.edu` via search redirect) | `CC BY 4.0` | `541,909` instances | `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country` | High for UK B2B/retail basket & cancellation analysis; lacks channel, rep, and demographic dimensions. |
| 2 | **Brazilian E-Commerce Public Dataset by Olist** | Kaggle | `not verified` (requires Kaggle API/auth) | `CC BY-NC-SA 4.0` | `~99,441` orders (9 CSV tables) | `order_id`, `customer_id`, `order_status`, `order_purchase_timestamp`, `price`, `freight_value`, `payment_value`, `product_category_name`, `review_score` | Very high for multi-table Star Schema; requires joining 9 files and Portuguese translation. |
| 3 | **Sample - Superstore Sales Dataset** | Kaggle / Tableau Sample Mirrors | `not verified` (mirror-dependent) | `not verified` (mirrors list `CC0` / `ODbL` / educational sample) | `~9,994` rows | `Row ID`, `Order ID`, `Order Date`, `Ship Date`, `Ship Mode`, `Segment`, `Region`, `Category`, `Sub-Category`, `Sales`, `Quantity`, `Discount`, `Profit` | Classic retail schema; `<10k` rows and lacks controlled QA injections or rep/age segments. |

**Data-Source Decision:** Per Section 3b, a **100% synthetic multi-table dataset** (`scripts/generate_data.py`, `RANDOM_SEED = 42`) is used as the primary dataset so the project demonstrates relational tables across 24 full months (`2024–2025`), realistic business drivers, lifecycle statuses, and 10 controlled QA anomalies. *(Note: the user's earlier `data/raw/sales_100k.csv` remains archived in `data/raw/` untouched, while all active `data/clean/` tables, SQL scripts, KPIs, charts, notebook, and Streamlit app run on the synthetic 24-month dataset.)*

---

## 2. Driver, Seasonality & Outcome Logic
* **Configuration (`RANDOM_SEED = 42`):** `15,000` base transactions across `2024-01-01` to `2025-12-31` (`24` months), `40` products across `8` categories (`Electronics`, `Home & Kitchen`, `Apparel`, `Sports & Outdoors`, `Beauty & Personal Care`, `Books & Media`, `Toys & Games`, `Office Supplies`), `25` regional/city markets across `5` regions (`North`, `South`, `East`, `West`, `Central`) and `4` channels, `45` customer segments, and `30` sales reps.
* **Seasonality Weights:** Monthly order sampling weights boost **November (`1.35x`)** and **December (`1.45x`)** for Q4 holidays, **March (`1.12x`)** and **August (`1.15x`)** for spring/back-to-school, and dip in **February (`0.85x`)**.
* **Quantity & Price Drivers:** `Wholesale Partner` and `Corporate`/`VIP Loyalty` segments order higher quantities (`2–6` units vs `1–3` for Consumer).
* **Discount & Promo Logic:** `is_promo_applied` triggers in `~38%` of orders (higher in Q4 and `Apparel`/`Electronics`), applying `8%–22%` discount off `gross_sales`.
* **Order Lifecycle Outcomes:**
  * `Completed` (`~86%`): valid `ship_date` (`1–7` days after `order_date`, faster for `Senior` reps), positive `gross_sales` and `net_sales`.
  * `Returned` (`~6%`): valid `ship_date`, higher return probability in `Apparel` (`~11%`) and `Beauty` (`~8%`) than `Books` (`~3%`), tracked in return-rate KPIs without counting toward realized net revenue.
  * `Pending` (`~4%`) & `Cancelled` (`~4%`): legitimately empty `ship_date` and `net_sales` (and `NULL` `gross_sales` for `Cancelled`) that **must be retained** during cleaning without fabricating zeros.

---

## 3. Ten Controlled Data-Quality Injections (Section 3d)
Logged automatically to `reports/injected_issues_manifest.csv`:
1. `legitimately_empty_status_rows`: Pending/Cancelled orders with intentionally empty fulfillment/outcome fields (not errors)
2. `duplicate_records`: Exact duplicate rows appended (`150` rows)
3. `missing_non_key_demographics`: Null `customer_age` / `customer_gender` (`200` rows)
4. `inconsistent_category_labels`: Mixed case, whitespace, and typos like `"Electrnics"`, `"  apparel "` (`180` rows)
5. `invalid_categorical_values`: Invalid `product_category` (`"Unknown_Cat_X"`) and invalid `sales_channel` (`60` rows)
6. `incorrect_date_formats`: Mixed `DD/MM/YYYY`, `YYYY.MM.DD`, and unparseable `"bad-date"` strings (`120` rows)
7. `ship_date_before_order_date`: Negative fulfillment duration where `ship_date < order_date` (`80` rows)
8. `impossible_numeric_values`: Negative `gross_sales`, invalid `0` `gross_sales` on `Completed` orders, negative `discount_amount`, or `customer_age = 185` (`100` rows)
9. `orphan_foreign_keys`: Non-existent `product_id = 9999` or `region_id = 9999` (`70` rows)
10. `inconsistent_flag_encodings`: Mixed `"Y"`, `"N"`, `"1"`, `"0"`, `"true"`, `"False"`, `"yes"`, `"no"` (`200` rows)
