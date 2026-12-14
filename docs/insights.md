# Insights and Business Recommendations — Sales Performance Dashboard

> **Data Provenance Note:** The primary dataset (`data/raw/sales_100k.csv`) and companion QA batch (`data/raw/qa_injected_batch.csv`) are synthetic/Faker-style retail datasets. All findings below describe statistical patterns and relationships observed in the generated data, not real-world corporate facts.

---

## 1. Data-Driven Findings (Computed from Validated `data/clean/` Tables)

1. **Exact Revenue Integrity Across 90,000 Valid Orders:**  
   Out of `100,000` raw records, `90,000` validated orders generated **\$49,515,372.53** in Gross Sales, **\$2,242,231.40** in Discounts, and **\$47,273,141.13** in Net Sales (`95.47%` net-to-gross retention; `4.53%` average discount rate), reconciling against the raw CSV with **0.000000%** variance.
2. **March Peak vs. Partial-Month September Cutoff:**  
   **March 2024** recorded the highest monthly revenue at **\$6,178,331.00** (`11,241` orders, `+11.39%` MoM, `\$199,301.00/day`), while **February 2024** was the lowest full month at **\$5,546,585.39** (`10,115` orders, `-6.52%` MoM) due to having 29 calendar days. **September 2024** totaled **\$1,958,712.57** (`3,511` orders, `-67.60%` MoM) only because records end on **2024-09-10**; its daily run-rate (`\$195,871.26/day`) actually exceeds the 254-day overall average (`\$194,942.41/day`).
3. **Highly Balanced Category Portfolio (Low Concentration Risk):**  
   **Movies** ranks #1 at **\$2,127,649.79** (`3,828` orders, `4.30%` share, AOV `\$555.81`), followed closely by **Toys** (`\$2,107,808.73`, `4.26%`) and **Books** (`\$2,104,440.86`, `4.25%`). The Top 10 categories account for **42.35%** (`\$20,972,121.27`) of total revenue, meaning revenue is spread evenly across all 24 categories (`~4.0%–4.3%` each) rather than concentrated in a single Pareto winner.
4. **Uniform Order Economics Across Demographics & Discount Tiers:**  
   Overall Mean Order Value (**\$550.17**) and Median Order Value (**\$550.10**) are nearly identical, and Average Order Value stays tightly clustered (`\$542.93` – `\$554.59`) across all 15 `Customer_Gender x Age_Group` segments. The `55+` cohort generates the largest slice of volume simply because it spans 15 age years (`55–69`) compared to 10-year middle brackets.
5. **High-Cardinality Locality Strings & 10% Upstream Null Drop:**  
   Raw `Sales_Region` contains `38,107` distinct locality names (`35,888` in cleaned data), with `50.08%` (`\$24,797,526.63`) falling into unprefixed `Other` localities and `6.91%–7.41%` across each directional/geographic prefix (`North` through `West`). Additionally, exactly **10,000 rows (`10.0%`)** in `sales_100k.csv` arrived with null values across all four monetary/demographic columns simultaneously.

---

## 2. Five Practical Recommendations
1. **Monitor Daily Run-Rate Alongside MoM Growth:** Display `Daily Run-Rate Sales` (`\$194,942.41/day`) next to MoM % on executive cards so partial reporting windows (such as Sep 1–10) are not misinterpreted as sudden demand collapses.
2. **Audit Upstream POS/ETL Capture for the 10% Null Rate:** Investigate why `10,000` records arrived with valid `Sales_ID`, `Product_Category`, `Sales_Region`, and `Date_of_Sale` while dropping `Sales_Amount`, `Discount`, `Customer_Age`, and `Customer_Gender`.
3. **Standardize Geography Hierarchy at Ingestion:** Map free-text city/locality names (`35,888` values) to standardized State/Territory ISO codes upstream to enable native filled-map visuals in Power BI and Streamlit.
4. **Introduce SKU & Unit Quantity Fields:** Capture `product_sku` and `quantity` alongside `Product_Category` so merchandising teams can separate unit volume growth from ticket-price changes.
5. **Run Targeted Category Margin Experiments:** Because `Discount` (`\$0–\$50`) is currently spread uniformly (`~4.53%`), test targeted promotions on lagging categories to measure true price elasticity rather than flat discounting.

---

## 3. Three Operational Improvements
1. **Automated Quarantine & Schema Gate in ETL:** Keep the `scripts/clean_data.py` quarantine gate (`<= 0.1%` reconciliation check) in CI/CD so incomplete transactions never enter executive `FACT_SALES` tables silently.
2. **Pre-Aggregated Star Schema Refresh:** Schedule `clean_data.py` and `analyze_data.py` before BI dataset refreshes to update `reports/kpis.json`, `reports/charts/`, Power BI, and Streamlit from one source of truth.
3. **Shared Slicer Dictionary Across BI Tools:** Keep `region_group`, `product_category`, `year_month`, `customer_gender`, and `age_group` identical across Oracle views, Power BI DAX, and Streamlit filters so numbers match across teams.

---

## 4. Three Project Limitations
1. **Truncated 8.3-Month Window:** Data spans only `2024-01-01` to `2024-09-10`, preventing full Year-over-Year (YoY) comparisons or Q4 holiday seasonality measurement on the primary dataset.
2. **Absence of Cost/Margin & Quantity Fields:** The dataset provides `Sales_Amount` and `Discount` without `Cost_of_Goods_Sold (COGS)` or `Quantity`, restricting profitability analysis to Gross-to-Net retention (`95.47%`).
3. **Synthetic Locality & Uniform Distribution Structure:** Faker-generated city strings and uniform price/discount distributions limit real-world geographic clustering and causal driver inference.
