# Star Schema and ER Diagram Documentation

## 1. Star Schema Overview
The synthetic OmniRetail warehouse follows a **Star Schema** centered on `FACT_SALES` (`14,755` validated orders across `2024–2025`), linked to five dimension tables including **role-playing `DIM_DATE`** (`order_date_key` and nullable `ship_date_key`), plus `STG_SALES_RAW` for raw ingestion auditing. See `docs/er_diagram.mmd` for the Mermaid ER source.

---

## 2. Fact Grain and Relationships
* **Fact Grain (`FACT_SALES`):** One row = **one validated retail sales order (`sales_id`)** across `Completed`, `Returned`, `Pending`, or `Cancelled` lifecycle states.
* **Relationships (`1` Dimension -> `Many` Fact):**
  * `DIM_DATE(date_key)` 1:N `FACT_SALES(order_date_key)` (Required order date)
  * `DIM_DATE(date_key)` 1:N `FACT_SALES(ship_date_key)` (Role-playing ship date; NULL for `Pending`/`Cancelled` or invalid negative durations)
  * `DIM_PRODUCT(product_id)` 1:N `FACT_SALES(product_id)` (`40` products across `8` categories)
  * `DIM_REGION(region_id)` 1:N `FACT_SALES(region_id)` (`100` region/city/channel combinations across `5` regions and `4` channels)
  * `DIM_CUSTOMER_SEGMENT(segment_id)` 1:N `FACT_SALES(segment_id)` (`45` segments across `Consumer`/`Corporate`/`VIP Loyalty`, `3` genders, `5` age groups)
  * `DIM_SALES_REP(rep_id)` 1:N `FACT_SALES(rep_id)` (`30` reps across `Senior`/`Mid-Level`/`Associate` tiers)

---

## 3. Recreating in draw.io (app.diagrams.net)
1. Open **https://app.diagrams.net** -> **Create New Diagram -> Blank Diagram**.
2. Click **`+` -> Advanced -> Mermaid...**, paste `docs/er_diagram.mmd`, and click **Insert**.
3. Style `FACT_SALES` in Navy (`#1F4E78`) and arrange the 5 dimension tables radially around it, labeling the two role-playing links from `DIM_DATE` (`order_date_key` and `ship_date_key`).
