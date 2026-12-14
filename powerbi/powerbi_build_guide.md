# Power BI Desktop 3-Page Build Guide (Synthetic 24-Month Star Schema)

Use this step-by-step guide to build or refresh `powerbi/Sales_Performance_Dashboard.pbix` against the cleaned synthetic Star Schema CSVs in `data/clean/` (`2024–2025`, `14,755` validated orders, `\$4,800,282.70` Completed Net Sales).

*(Note: The existing `powerbi/Sales_Performance_Dashboard.pbix` on disk reflects an earlier single-page snapshot and has not been modified programmatically because `.pbix` requires Power BI Desktop GUI.)*

---

## 1. Data Model & Theme Setup
1. Open **Power BI Desktop** -> **View -> Themes -> Browse for themes** -> select `powerbi/theme.json`.
2. **Get data -> Text/CSV** and load all 6 tables from `data/clean/`: `fact_sales.csv`, `dim_date.csv`, `dim_product.csv`, `dim_region.csv`, `dim_customer_segment.csv`, `dim_sales_rep.csv`.
3. In **Model View**, set relationships (`1-to-Many`):
   * `dim_date[date_key]` -> `fact_sales[order_date_key]` (**Active**)
   * `dim_date[date_key]` -> `fact_sales[ship_date_key]` (**Inactive** role-playing relationship)
   * `dim_product[product_id]` -> `fact_sales[product_id]`
   * `dim_region[region_id]` -> `fact_sales[region_id]`
   * `dim_customer_segment[segment_id]` -> `fact_sales[segment_id]`
   * `dim_sales_rep[rep_id]` -> `fact_sales[rep_id]`
4. Mark `dim_date` as the **Date Table** on `full_date`.
5. Create drill-down hierarchies:
   * **Date Hierarchy:** `year_num` -> `quarter_num` -> `year_month` -> `full_date`
   * **Product Hierarchy:** `product_category` -> `sub_category` -> `product_name`
   * **Region Hierarchy:** `region_name` -> `state_or_city`
6. Create `_Measures` and paste all measures from `powerbi/dax_measures.dax`.

---

## 2. Shared Slicers (Sync Across All 3 Pages)
1. `dim_date[year_month]` (Date slicer)
2. `dim_region[region_name]`
3. `dim_region[sales_channel]`
4. `dim_product[product_category]`
5. `dim_customer_segment[segment_name]`

---

## 3. Three-Page Layout

### Page 1: Executive Overview
* **4–6 KPI Cards:** `Total Net Sales` (`$4.80M`), `Total Gross Sales` (`$5.09M`), `Total Valid Orders` (`14,755`), `Return Rate %` (`6.54%`), `Average Order Value` (`$401.94`), `Avg Discount Rate %` (`5.61%`).
* **Trend Chart:** Line chart (`Date Hierarchy` vs `Total Gross Sales` and `Total Net Sales`).
* **3 Breakdown Charts:**
  1. Completed Net Sales by `Product Hierarchy`
  2. Completed Net Sales by `sales_channel`
  3. Order Lifecycle Donut (`fact_sales[order_status]`)

### Page 2: Performance and Drivers
* **Return Rate % by Category** (`product_category` vs `Return Rate %`)
* **MoM Net Sales Growth %** (`year_month` vs `MoM Net Sales Growth %`)
* **Rep Tier Comparison:** `rep_tier` vs `Total Net Sales` and `Avg Fulfillment Days`

### Page 3: Segments and Details
* **Region x Channel Matrix:** `region_name` x `sales_channel` showing `Total Net Sales`
* **Customer Segment Chart:** `segment_name` & `age_group` vs `Average Order Value`
* **Detail Table:** `sales_id`, `order_status`, `product_name`, `region_name`, `sales_channel`, `sales_representative`, `gross_sales`, `discount_amount`, `net_sales`, `fulfillment_days`
