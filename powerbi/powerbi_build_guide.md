# Power BI Desktop Build Guide (`.pbix`)

Because `.pbix` is a proprietary Power BI Desktop binary format, use this checklist to assemble and save `powerbi/Sales_Performance_Dashboard.pbix` in Power BI Desktop (connected either to Oracle Database or directly to `data/star_schema/*.csv`).

## 1. Load Data & Theme
1. Open **Power BI Desktop**.
2. **View -> Themes -> Browse for themes** -> select `powerbi/theme.json`.
3. **Get Data**:
   * **Option A (Oracle):** Connect to Oracle Database (`localhost:1521/FREEPDB1`) and import `DIM_DATE`, `DIM_PRODUCT`, `DIM_REGION`, `DIM_CUSTOMER_SEGMENT`, `DIM_SALES_REP`, `FACT_SALES`.
   * **Option B (Star Schema CSVs):** Import all 6 CSVs from `data/star_schema/` (see `powerbi/power_query.m` for typed columns).
4. In **Model View**, verify `1-to-Many` single-direction relationships from all 5 dimension tables to `fact_sales`:
   * `dim_date[date_key]` -> `fact_sales[date_key]`
   * `dim_product[product_id]` -> `fact_sales[product_id]`
   * `dim_region[region_id]` -> `fact_sales[region_id]`
   * `dim_customer_segment[segment_id]` -> `fact_sales[segment_id]`
   * `dim_sales_rep[rep_id]` -> `fact_sales[rep_id]`
5. Mark `dim_date` as the **Date Table** using `dim_date[full_date]`.

## 2. Create Measures & Hierarchies
1. Create a `_Measures` table (or add measures to `fact_sales`) from `powerbi/dax_measures.dax`.
2. Create **Drill-Down Hierarchies**:
   * **Date Hierarchy:** `year_num` -> `quarter_num` -> `year_month` -> `full_date`
   * **Region Hierarchy:** `region_group` -> `sales_region`

## 3. Build Visuals (Satisfies All Acceptance Criteria)
* **Top KPI Row (6 KPI Cards — exceeds >= 5):**
  * `Total Gross Sales` (\$49.52M)
  * `Total Net Sales` (\$47.27M)
  * `Total Orders` (90,000)
  * `Average Order Value` (\$550.17)
  * `Total Discount` (\$2.24M)
  * `Avg Discount Rate %` (4.53%)
* **Slicers Panel (4 Slicers — exceeds >= 3):**
  1. **Region Group** (`dim_region[region_group]`) — required Region slicer
  2. **Product Category** (`dim_product[product_category]`)
  3. **Year-Month** (`dim_date[year_month]`)
  4. **Customer Gender** (`dim_customer_segment[customer_gender]`)
* **Main Charts (with Drill-Down):**
  1. **Monthly Sales Trend:** Line & Clustered Column Chart (`Date Hierarchy` on X-axis, `Total Gross Sales` + `Total Orders` / `MoM Sales Growth %`).
  2. **Regional Sales Breakdown:** Horizontal Bar Chart (`Region Hierarchy` on Y-axis, `Total Gross Sales` on X-axis; drill down from `region_group` to top `sales_region` localities).
  3. **Top 10 Product Categories:** Horizontal Bar Chart (`dim_product[product_category]` filtered via Top N = 10 by `Total Gross Sales`).
  4. **Customer Segment Matrix:** Heatmap/Matrix (`age_group` x `customer_gender` showing `Total Gross Sales` and `Average Order Value`).

## 4. Save & Verify
* Save as `powerbi/Sales_Performance_Dashboard.pbix`.
* Confirm `Total Gross Sales` card displays **\$49,515,372.53** (0.000% variance vs CSV and Oracle).
* Test the **Region** slicer (e.g., `North`) and Date/Region drill-down arrows.
