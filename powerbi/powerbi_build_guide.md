# Power BI Desktop 3-Page Build Guide (`.pbix`)

An existing single-page `.pbix` (`powerbi/Sales_Performance_Dashboard.pbix`) is already built and verified in this repository. Use this guide to extend it into the full **3-Page Executive Report** (or rebuild cleanly from `data/clean/*.csv`).

---

## 1. Data Model & Theme Setup
1. Open **Power BI Desktop** (`powerbi/Sales_Performance_Dashboard.pbix` or a new Blank Report).
2. Apply theme: **View -> Themes -> Browse for themes** -> select `powerbi/theme.json`.
3. Import all 6 Star Schema tables from `data/clean/` (or `data/star_schema/`): `fact_sales.csv`, `dim_date.csv`, `dim_product.csv`, `dim_region.csv`, `dim_customer_segment.csv`, `dim_sales_rep.csv` (see `powerbi/power_query.m`).
4. Verify `1-to-Many` relationships in **Model View** (`date_key`, `product_id`, `region_id`, `segment_id`, `rep_id`) and mark `dim_date` as the **Date Table** on `full_date`.
5. Create hierarchies for drill-down:
   * **Date Hierarchy:** `year_num` -> `quarter_num` -> `year_month` -> `full_date`
   * **Region Hierarchy:** `region_group` -> `sales_region`
6. Add all measures from `powerbi/dax_measures.dax` into `_Measures` and format currencies (`$`, 2 decimals), counts (`#,##0`), and percentages (`0.00%`).

---

## 2. Shared Slicers Panel (Sync Across All 3 Pages)
Add 5 slicers (using **View -> Sync slicers** across Pages 1–3):
1. **Date Range / Month:** `dim_date[year_month]`
2. **Region Group:** `dim_region[region_group]`
3. **Product Category:** `dim_product[product_category]`
4. **Customer Gender:** `dim_customer_segment[customer_gender]`
5. **Age Group:** `dim_customer_segment[age_group]`

---

## 3. Three-Page Report Layout

### Page 1: Executive Overview
* **4–6 KPI Cards (Top Row):** `Total Gross Sales` (`$49.52M`), `Total Net Sales` (`$47.27M`), `Total Orders` (`90,000`), `Average Order Value` (`$550.17`), `Avg Discount Rate %` (`4.53%`), `Daily Run-Rate Sales` (`$194.94K`).
* **Trend Chart:** Line & Clustered Column (`Date Hierarchy` on X-axis; `Total Gross Sales` + `Daily Run-Rate Sales`).
* **3 Breakdown Charts:**
  1. Top 10 Product Categories (Horizontal Bar, Top N = 10 by `Total Gross Sales`)
  2. Regional Sales by `Region Hierarchy` (Horizontal Bar with drill-down to `sales_region`)
  3. Weekday vs Weekend Sales Donut (`dim_date[is_weekend]`)

### Page 2: Performance and Drivers
* **MoM Sales Growth (%) Waterfall / Bar Chart:** `dim_date[year_month]` vs `MoM Sales Growth %`
* **Driver Scatter Plot:** `Avg Discount Rate %` (X) vs `Average Order Value` (Y) sized by `Total Orders` across `product_category`
* **Top 5 vs Bottom 5 Category Ranking Table:** `product_category`, `Category Sales Rank`, `Total Gross Sales`, `Net Retention %`, `Avg Discount Rate %`

### Page 3: Segments and Details
* **Customer Segment Matrix/Heatmap:** `dim_customer_segment[age_group]` (rows) x `customer_gender` (columns) showing `Total Gross Sales` and `Average Order Value`
* **Geography Detail Chart:** `dim_region[region_group]` -> `sales_region` (Top 15 localities)
* **Detail Transaction / Rep Table:** `sales_id`, `full_date`, `product_category`, `region_group`, `sales_region`, `sales_representative`, `sales_amount`, `discount_amount`, `net_sales`
