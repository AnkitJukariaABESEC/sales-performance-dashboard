# Star Schema and ER Diagram Documentation

## 1. Star Schema Design Overview
The analytical warehouse follows a classic **Star Schema** centered on `FACT_SALES` (`90,000` rows) connected to five conformed dimension tables via `1-to-Many` surrogate foreign keys, plus an audit staging table (`STG_SALES_RAW`). The standalone Mermaid ER definition is stored in `docs/er_diagram.mmd`.

---

## 2. Fact Grain and Relationships
* **Fact Grain (`FACT_SALES`):** One row equals **one validated retail sales transaction** (`sales_id`).
* **Relationships (`1` Dimension -> `Many` Fact):**
  * `DIM_DATE(date_key)` 1:N `FACT_SALES(date_key)` — Calendar attributes (`year_num`, `quarter_num`, `month_num`, `year_month`, `is_weekend`).
  * `DIM_PRODUCT(product_id)` 1:N `FACT_SALES(product_id)` — `24` canonical product categories.
  * `DIM_REGION(region_id)` 1:N `FACT_SALES(region_id)` — `35,888` locality strings mapped to `8` geographic `region_group` buckets (`North`, `South`, `East`, `West`, `Lake`, `Port`, `New`, `Other`).
  * `DIM_CUSTOMER_SEGMENT(segment_id)` 1:N `FACT_SALES(segment_id)` — `15` segments (`3` genders x `5` age brackets).
  * `DIM_SALES_REP(rep_id)` 1:N `FACT_SALES(rep_id)` — `65,370` sales representatives.

---

## 3. Recreating the Diagram in draw.io (app.diagrams.net)
1. Open **https://app.diagrams.net** (draw.io) -> **Create New Diagram -> Blank Diagram**.
2. Click **`+` (Insert) -> Advanced -> Mermaid...** (or **Arrange -> Insert -> Advanced -> Mermaid**).
3. Copy the entire contents of `docs/er_diagram.mmd` and paste it into the Mermaid dialog, then click **Insert**.
4. Alternatively, use **Entity Relation** shapes (`Table` blocks from the left **Entity Relation** shape library): place `FACT_SALES` in the center (fill `#1F4E78` header), surround it with the 5 `DIM_*` tables, and draw `1-to-Many` crow's-foot connectors on `date_key`, `product_id`, `region_id`, `segment_id`, and `rep_id`.
5. Export as **PNG/SVG** (`File -> Export as`) for presentations or reports.
