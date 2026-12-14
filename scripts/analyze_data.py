"""Python KPI computation and publication-ready visualization generator (Pandas, NumPy, Matplotlib, Seaborn)."""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

sns.set_theme(style="whitegrid", palette="deep")
NAVY = "#1F4E78"
BLUE = "#2E75B6"
TEAL = "#00A896"
AMBER = "#F39C12"
CORAL = "#E74C3C"


def load_cleaned_data() -> pd.DataFrame:
    """Load and join cleaned star-schema CSVs from data/clean/."""
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    dim_prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    dim_reg = pd.read_csv(CLEAN_DIR / "dim_region.csv")
    dim_seg = pd.read_csv(CLEAN_DIR / "dim_customer_segment.csv")

    df = (
        fact.merge(dim_date, on="date_key", how="left")
        .merge(dim_prod, on="product_id", how="left")
        .merge(dim_reg, on="region_id", how="left")
        .merge(dim_seg, on="segment_id", how="left")
    )
    return df


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute all 10 documented KPIs with explicit zero-division protection."""
    total_orders = int(df["sales_id"].nunique())
    total_gross = round(float(df["sales_amount"].sum()), 2)
    total_net = round(float(df["net_sales"].sum()), 2)
    total_discount = round(float(df["discount_amount"].sum()), 2)
    active_days = int(df["date_key"].nunique())

    aov = round(total_gross / total_orders, 2) if total_orders else 0.0
    median_order = round(float(df["sales_amount"].median()), 2) if total_orders else 0.0
    avg_discount_rate = round((total_discount / total_gross) * 100.0, 2) if total_gross else 0.0
    net_retention_pct = round((total_net / total_gross) * 100.0, 2) if total_gross else 0.0
    daily_run_rate = round(total_gross / active_days, 2) if active_days else 0.0

    cat_sales = (
        df.groupby("product_category", as_index=False)["sales_amount"]
        .sum()
        .sort_values("sales_amount", ascending=False)
    )
    top_cat_name = str(cat_sales.iloc[0]["product_category"])
    top_cat_sales = round(float(cat_sales.iloc[0]["sales_amount"]), 2)
    top_cat_share = round((top_cat_sales / total_gross) * 100.0, 2) if total_gross else 0.0
    top_10_sales = round(float(cat_sales.head(10)["sales_amount"].sum()), 2)
    top_10_share = round((top_10_sales / total_gross) * 100.0, 2) if total_gross else 0.0

    monthly = (
        df.groupby(["year_num", "month_num", "month_name", "year_month"], as_index=False)
        .agg(
            orders=("sales_id", "count"),
            active_days=("date_key", "nunique"),
            gross_sales=("sales_amount", "sum"),
            net_sales=("net_sales", "sum"),
        )
        .sort_values(["year_num", "month_num"])
    )
    monthly["gross_sales"] = monthly["gross_sales"].round(2)
    monthly["net_sales"] = monthly["net_sales"].round(2)
    monthly["daily_run_rate"] = (monthly["gross_sales"] / monthly["active_days"]).round(2)
    monthly["prior_month_sales"] = monthly["gross_sales"].shift(1)
    monthly["mom_growth_pct"] = (
        (monthly["gross_sales"] - monthly["prior_month_sales"]) / monthly["prior_month_sales"] * 100.0
    ).round(2)

    return {
        "total_orders": total_orders,
        "total_gross_sales": total_gross,
        "total_net_sales": total_net,
        "total_discount": total_discount,
        "average_order_value": aov,
        "median_order_value": median_order,
        "avg_discount_rate_pct": avg_discount_rate,
        "net_to_gross_retention_pct": net_retention_pct,
        "daily_run_rate_sales": daily_run_rate,
        "active_selling_days": active_days,
        "top_category_name": top_cat_name,
        "top_category_sales": top_cat_sales,
        "top_category_share_pct": top_cat_share,
        "top_10_categories_share_pct": top_10_share,
        "monthly_trend": monthly.fillna(0).to_dict(orient="records"),
    }


def generate_charts(df: pd.DataFrame) -> list[str]:
    """Generate 7 clean, labeled PNG charts in reports/charts/."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []

    # 1. Trend over time (Monthly Gross/Net Sales + Daily Run-Rate)
    monthly = (
        df.groupby(["year_num", "month_num", "year_month"], as_index=False)
        .agg(
            gross_sales=("sales_amount", "sum"),
            net_sales=("net_sales", "sum"),
            active_days=("date_key", "nunique"),
        )
        .sort_values(["year_num", "month_num"])
    )
    monthly["daily_run_rate"] = monthly["gross_sales"] / monthly["active_days"]

    fig, ax1 = plt.subplots(figsize=(10, 5.2))
    x = np.arange(len(monthly))
    w = 0.38
    ax1.bar(x - w / 2, monthly["gross_sales"] / 1e6, width=w, color=NAVY, label="Gross Sales ($M)")
    ax1.bar(x + w / 2, monthly["net_sales"] / 1e6, width=w, color=TEAL, label="Net Sales ($M)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly["year_month"], rotation=20)
    ax1.set_ylabel("Sales Revenue ($ Millions)")
    ax1.set_title("Monthly Gross vs Net Sales & Daily Run-Rate (Jan–Sep 2024)", fontweight="bold", pad=12)

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["daily_run_rate"] / 1e3, color=AMBER, marker="o", linewidth=2.2, label="Daily Run-Rate ($K/day)")
    ax2.set_ylabel("Daily Run-Rate ($ Thousands / Day)")
    ax2.set_ylim(0, max(monthly["daily_run_rate"] / 1e3) * 1.25)

    ax1.annotate("Sep 1–10 partial month", xy=(8, monthly.iloc[8]["gross_sales"] / 1e6), xytext=(6.2, 3.3),
                 arrowprops=dict(arrowstyle="->", color=CORAL), fontsize=9, color=CORAL, fontweight="bold")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="lower left", frameon=True)
    fig.tight_layout()
    p1 = CHARTS_DIR / "01_monthly_sales_trend.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(str(p1))

    # 2. Distribution by Main Category (All 24 Categories)
    cat_agg = (
        df.groupby("product_category", as_index=False)["sales_amount"]
        .sum()
        .sort_values("sales_amount", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(10, 7.2))
    ax.barh(cat_agg["product_category"], cat_agg["sales_amount"] / 1e6, color=BLUE)
    ax.set_xlabel("Total Gross Sales ($ Millions)")
    ax.set_title("Gross Sales Distribution Across All 24 Product Categories", fontweight="bold", pad=12)
    ax.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.2fM"))
    fig.tight_layout()
    p2 = CHARTS_DIR / "02_category_distribution.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved.append(str(p2))

    # 3. Discount Rate (%) & AOV by Customer Segment (Age Group x Gender)
    seg_agg = (
        df.groupby(["age_group", "customer_gender"], as_index=False)
        .agg(gross=("sales_amount", "sum"), disc=("discount_amount", "sum"), aov=("sales_amount", "mean"))
    )
    seg_agg["discount_rate_pct"] = seg_agg["disc"] / seg_agg["gross"] * 100.0
    age_order = ["18-24", "25-34", "35-44", "45-54", "55+"]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.barplot(data=seg_agg, x="age_group", y="discount_rate_pct", hue="customer_gender", order=age_order, ax=axes[0])
    axes[0].set_title("Average Discount Rate (%) by Age & Gender", fontweight="bold")
    axes[0].set_xlabel("Age Group")
    axes[0].set_ylabel("Discount Rate (%)")
    axes[0].set_ylim(4.0, 5.0)

    sns.barplot(data=seg_agg, x="age_group", y="aov", hue="customer_gender", order=age_order, ax=axes[1])
    axes[1].set_title("Average Order Value ($) by Age & Gender", fontweight="bold")
    axes[1].set_xlabel("Age Group")
    axes[1].set_ylabel("Average Order Value ($)")
    axes[1].set_ylim(500, 575)
    fig.tight_layout()
    p3 = CHARTS_DIR / "03_segment_discount_and_aov.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(str(p3))

    # 4. Distribution of Key Numeric Measure (Sales Amount & Net Sales by Discount Tier)
    df_plot = df.copy()
    df_plot["discount_tier"] = np.where(
        df_plot["discount_amount"] < 15,
        "Low (<$15)",
        np.where(df_plot["discount_amount"] <= 35, "Medium ($15-$35)", "High (>$35)"),
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.histplot(df_plot["sales_amount"], bins=30, kde=True, color=NAVY, ax=axes[0])
    axes[0].axvline(df_plot["sales_amount"].mean(), color=CORAL, linestyle="--", label=f"Mean: ${df_plot['sales_amount'].mean():.2f}")
    axes[0].axvline(df_plot["sales_amount"].median(), color=TEAL, linestyle="-.", label=f"Median: ${df_plot['sales_amount'].median():.2f}")
    axes[0].set_title("Gross Sales Amount Distribution", fontweight="bold")
    axes[0].set_xlabel("Sales Amount ($)")
    axes[0].legend()

    sns.boxplot(data=df_plot, x="discount_tier", y="net_sales", hue="discount_tier", legend=False, order=["Low (<$15)", "Medium ($15-$35)", "High (>$35)"], palette="Blues", ax=axes[1])
    axes[1].set_title("Net Sales Distribution by Discount Tier", fontweight="bold")
    axes[1].set_xlabel("Discount Tier")
    axes[1].set_ylabel("Net Sales ($)")
    fig.tight_layout()
    p4 = CHARTS_DIR / "04_sales_amount_distribution.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved.append(str(p4))

    # 5. Top 5 vs Bottom 5 Product Categories Ranking
    ranked_cats = cat_agg.sort_values("sales_amount", ascending=False)
    top5 = ranked_cats.head(5).assign(tier="Top 5")
    bot5 = ranked_cats.tail(5).assign(tier="Bottom 5")
    tb = pd.concat([top5, bot5]).sort_values("sales_amount", ascending=True)
    colors = [TEAL if t == "Top 5" else CORAL for t in tb["tier"]]

    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    ax.barh(tb["product_category"], tb["sales_amount"] / 1e6, color=colors)
    ax.set_xlabel("Total Gross Sales ($ Millions)")
    ax.set_title("Top 5 vs Bottom 5 Product Categories by Gross Sales", fontweight="bold", pad=12)
    ax.set_xlim(1.9, 2.2)
    fig.tight_layout()
    p5 = CHARTS_DIR / "05_top_bottom_categories_ranking.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    saved.append(str(p5))

    # 6. Two-Dimension Relationship Heatmap (Top 10 Categories x Region Group AOV)
    top10_names = ranked_cats.head(10)["product_category"].tolist()
    pivot_aov = (
        df[df["product_category"].isin(top10_names)]
        .pivot_table(index="product_category", columns="region_group", values="sales_amount", aggfunc="mean")
        .loc[top10_names]
    )
    fig, ax = plt.subplots(figsize=(10.5, 6.0))
    sns.heatmap(pivot_aov, annot=True, fmt=".1f", cmap="YlGnBu", linewidths=0.5, ax=ax)
    ax.set_title("Average Order Value ($) Heatmap: Top 10 Categories x Region Group", fontweight="bold", pad=12)
    ax.set_xlabel("Region Group")
    ax.set_ylabel("Product Category")
    fig.tight_layout()
    p6 = CHARTS_DIR / "06_category_region_heatmap.png"
    fig.savefig(p6, dpi=150)
    plt.close(fig)
    saved.append(str(p6))

    # 7. Regional Group Revenue Share
    reg_agg = (
        df.groupby("region_group", as_index=False)["sales_amount"]
        .sum()
        .sort_values("sales_amount", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    sns.barplot(data=reg_agg, x="region_group", y=reg_agg["sales_amount"] / 1e6, color=NAVY, ax=ax)
    ax.set_title("Gross Sales by Derived Region Group", fontweight="bold", pad=12)
    ax.set_xlabel("Region Group")
    ax.set_ylabel("Gross Sales ($ Millions)")
    fig.tight_layout()
    p7 = CHARTS_DIR / "07_regional_group_performance.png"
    fig.savefig(p7, dpi=150)
    plt.close(fig)
    saved.append(str(p7))

    return saved


def main() -> None:
    df = load_cleaned_data()
    kpis = compute_kpis(df)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORTS_DIR / "kpis.json", "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)
    charts = generate_charts(df)
    print(f"Saved KPIs to {REPORTS_DIR / 'kpis.json'}")
    print(f"Generated {len(charts)} charts in {CHARTS_DIR}")


if __name__ == "__main__":
    main()
