# Insights Summary — Sales Performance Dashboard

**Period Covered:** January 1, 2024 – September 10, 2024  
**Validated Population:** 90,000 orders (`10,000` incomplete null rows quarantined; `0.000%` sales variance vs raw CSV)

---

## 1. Executive KPI Snapshot

* **Total Gross Sales:** \$49,515,372.53
* **Total Net Sales:** \$47,273,141.13
* **Total Orders:** 90,000
* **Average Order Value (AOV):** \$550.17
* **Total Discounts:** \$2,242,231.40 (**4.53%** average discount rate)

---

## 2. Monthly Trend & Seasonality

* **Peak Month:** **March 2024** recorded the highest gross revenue at **\$6,178,331.00** (`11,241` orders), rebounding **+11.39%** MoM from February.
* **Strong Summer Stability:** **July 2024** (\$6,094,583.67) and **August 2024** (\$6,045,752.60) sustained >\$6.0M monthly revenue.
* **Lowest Full Month:** **February 2024** totaled **\$5,546,585.39** (`10,115` orders, `-6.52%` MoM), largely explained by the shorter 29-day calendar month.
* **Partial-Month Caveat (September 2024):** September data stops at **2024-09-10** (`3,511` orders, `\$1,958,712.57`). The `-67.60%` MoM figure is a partial-period artifact rather than a performance decline—daily average run-rate in early September (`~$195.9k/day`) matches the full-period average (`~$194.9k/day`).

---

## 3. Product Category Performance (Top 10)

Revenue is evenly distributed across all 24 product categories, with the Top 10 categories contributing **42.35%** of total revenue (`\$20,972,121.27`):

| Rank | Product Category | Orders | Gross Sales | Net Sales | AOV | Revenue Share |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Movies | 3,828 | \$2,127,649.79 | \$2,031,692.91 | \$555.81 | 4.30% |
| 2 | Toys | 3,834 | \$2,107,808.73 | \$2,011,454.28 | \$549.77 | 4.26% |
| 3 | Books | 3,832 | \$2,104,440.86 | \$2,010,070.71 | \$549.18 | 4.25% |
| 4 | Jewelry | 3,819 | \$2,098,907.32 | \$2,004,407.43 | \$549.60 | 4.24% |
| 5 | Appliances | 3,792 | \$2,096,142.06 | \$2,002,642.69 | \$552.78 | 4.23% |
| 6 | Personal Care | 3,824 | \$2,091,050.94 | \$1,997,015.04 | \$546.82 | 4.22% |
| 7 | Groceries | 3,788 | \$2,090,515.92 | \$1,995,140.71 | \$551.88 | 4.22% |
| 8 | Health | 3,794 | \$2,087,823.44 | \$1,994,152.59 | \$550.30 | 4.22% |
| 9 | Music | 3,761 | \$2,086,191.80 | \$1,992,370.85 | \$554.69 | 4.21% |
| 10 | Beauty | 3,811 | \$2,081,590.41 | \$1,985,775.33 | \$546.21 | 4.20% |

---

## 4. Regional & Customer Segment Takeaways

* **Regional Distribution:** Non-prefixed localities (`Other`, 16,246 cities) account for **50.08%** (`\$24,797,526.63`), while named prefix groups are evenly balanced between **6.91%** (`North`, `\$3,420,510.03`) and **7.41%** (`West`, `\$3,666,711.25`).
* **Demographic Stability:** AOV remains remarkably consistent (`\$542.93` – `\$554.59`) across all 15 Gender × Age segments, showing that pricing and discounting behavior is uniform across customer demographics.
* **Data Quality Opportunity:** 10% of raw records (`10,000` rows) are missing all four transactional/demographic values (`Sales_Amount`, `Discount`, `Customer_Age`, `Customer_Gender`) simultaneously, pointing to an upstream POS/ETL capture drop that engineering should investigate.

---

## 5. Recommendations

1. **Audit Upstream Capture for the 10% Null Rate:** Investigate why `10,000` transactions arrived with order IDs, categories, regions, and dates intact but zero pricing/customer fields.
2. **Use Daily Run-Rate for Partial Months:** Add a Days-in-Period normalized KPI alongside MoM growth so partial months (such as Sep 1–10) are not flagged as drops.
3. **Standardize Region Taxonomy:** Map raw city-level `Sales_Region` strings to official state/territory codes upstream to replace prefix-based grouping (`Other` vs `North`/`West`).
