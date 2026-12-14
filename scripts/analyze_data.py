"""Python KPI computation and chart generator for synthetic Sales Performance Dashboard."""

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
    """Load and join cleaned synthetic Star Schema CSVs from data/clean/."""
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    dim_prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    dim_reg = pd.read_csv(CLEAN_DIR / "dim_region.csv")
    dim_seg = pd.read_csv(CLEAN_DIR / "dim_customer_segment.csv")
    dim_rep = pd.read_csv(CLEAN_DIR / "dim_sales_rep.csv")

    df = (
        fact.merge(dim_date, left_on="order_date_key", right_on="date_key", how="left")
        .merge(dim_prod, on="product_id", how="left")
        .merge(dim_reg, on="region_id", how="left")
        .merge(dim_seg, on="segment_id", how="left")
        .merge(dim_rep, on="rep_id", how="left")
    )
    return df


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute all 10 documented KPIs with explicit numerators, denominators, and zero-division guards."""
    total_valid_orders = int(df["sales_id"].nunique())
    completed = df[df["order_status"] == "Completed"]
    returned = df[df["order_status"] == "Returned"]
    fulfilled_count = int(len(completed) + len(returned))

    completed_orders = int(len(completed))
    returned_orders = int(len(returned))
    pending_orders = int((df["order_status"] == "Pending").sum())
    cancelled_orders = int((df["order_status"] == "Cancelled").sum())

    completed_rate_pct = round(completed_orders / total_valid_orders * 100.0, 2) if total_valid_orders else 0.0
    return_rate_pct = round(returned_orders / fulfilled_count * 100.0, 2) if fulfilled_count else 0.0

    total_gross = round(float(completed["gross_sales"].sum()), 2)
    total_net = round(float(completed["net_sales"].sum()), 2)
    total_discount = round(float(completed["discount_amount"].sum()), 2)

    aov = round(total_gross / completed_orders, 2) if completed_orders else 0.0
    median_order = round(float(completed["gross_sales"].median()), 2) if completed_orders else 0.0
    avg_discount_rate = round(total_discount / total_gross * 100.0, 2) if total_gross else 0.0
    avg_fulfillment_days = round(float(df.loc[df["order_status"].isin(["Completed", "Returned"]), "fulfillment_days"].mean()), 2)

    cat_net = (
        completed.groupby("product_category", as_index=False)["net_sales"]
        .sum()
        .sort_values("net_sales", ascending=False)
    )
    top_cat_name = str(cat_net.iloc[0]["product_category"])
    top_cat_net = round(float(cat_net.iloc[0]["net_sales"]), 2)
    top_cat_share = round(top_cat_net / total_net * 100.0, 2) if total_net else 0.0
    top3_share = round(float(cat_net.head(3)["net_sales"].sum()) / total_net * 100.0, 2) if total_net else 0.0

    monthly = (
        completed.groupby(["year_num", "month_num", "month_name", "year_month"], as_index=False)
        .agg(
            completed_orders=("sales_id", "count"),
            gross_sales=("gross_sales", "sum"),
            net_sales=("net_sales", "sum"),
        )
        .sort_values(["year_num", "month_num"])
    )
    monthly["gross_sales"] = monthly["gross_sales"].round(2)
    monthly["net_sales"] = monthly["net_sales"].round(2)
    monthly["mom_net_growth_pct"] = (monthly["net_sales"].pct_change() * 100.0).round(2)

    return {
        "total_valid_orders": total_valid_orders,
        "completed_orders": completed_orders,
        "returned_orders": returned_orders,
        "pending_orders": pending_orders,
        "cancelled_orders": cancelled_orders,
        "completed_order_rate_pct": completed_rate_pct,
        "return_rate_pct": return_rate_pct,
        "total_gross_sales": total_gross,
        "total_net_sales": total_net,
        "total_discount": total_discount,
        "average_order_value": aov,
        "median_order_value": median_order,
        "avg_discount_rate_pct": avg_discount_rate,
        "avg_fulfillment_days": avg_fulfillment_days,
        "top_category_name": top_cat_name,
        "top_category_net_sales": top_cat_net,
        "top_category_share_pct": top_cat_share,
        "top_3_categories_share_pct": top3_share,
        "monthly_trend": monthly.fillna(0).to_dict(orient="records"),
    }


def generate_charts(df: pd.DataFrame) -> list[str]:
    """Generate 7 clean, labeled PNG charts in reports/charts/ from cleaned data only."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    for old_png in CHARTS_DIR.glob("*.png"):
        old_png.unlink()

    completed = df[df["order_status"] == "Completed"].copy()
    fulfilled = df[df["order_status"].isin(["Completed", "Returned"])].copy()
    saved: list[str] = []

    # 1. 24-Month Trend Over Time
    monthly = (
        completed.groupby(["year_num", "month_num", "year_month"], as_index=False)
        .agg(gross_sales=("gross_sales", "sum"), net_sales=("net_sales", "sum"))
        .sort_values(["year_num", "month_num"])
    )
    fig, ax = plt.subplots(figsize=(12, 5.0))
    ax.plot(monthly["year_month"], monthly["gross_sales"] / 1e3, marker="o", linewidth=2.2, color=NAVY, label="Gross Sales ($K)")
    ax.plot(monthly["year_month"], monthly["net_sales"] / 1e3, marker="s", linewidth=2.0, color=TEAL, label="Net Sales ($K)")
    ax.set_title("24-Month Completed Gross vs Net Sales Trend (2024–2025)", fontweight="bold", pad=12)
    ax.set_xlabel("Year-Month")
    ax.set_ylabel("Sales Revenue ($ Thousands)")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    fig.tight_layout()
    p1 = CHARTS_DIR / "01_monthly_sales_trend.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(str(p1))

    # 2. Distribution by Main Product Category
    cat_agg = (
        completed.groupby("product_category", as_index=False)["net_sales"]
        .sum()
        .sort_values("net_sales", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.barh(cat_agg["product_category"], cat_agg["net_sales"] / 1e3, color=BLUE)
    ax.set_xlabel("Completed Net Sales ($ Thousands)")
    ax.set_title("Completed Net Sales by Product Category", fontweight="bold", pad=12)
    ax.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.0fK"))
    fig.tight_layout()
    p2 = CHARTS_DIR / "02_category_distribution.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved.append(str(p2))

    # 3. Primary Rate (Return Rate %) by Category & Discount Rate by Segment
    cat_ret = (
        fulfilled.groupby("product_category", as_index=False)
        .agg(
            returned=("order_status", lambda s: (s == "Returned").sum()),
            total=("order_status", "count"),
        )
    )
    cat_ret["return_rate_pct"] = cat_ret["returned"] / cat_ret["total"] * 100.0
    cat_ret = cat_ret.sort_values("return_rate_pct", ascending=False)

    seg_disc = (
        completed.groupby("segment_name", as_index=False)
        .agg(disc=("discount_amount", "sum"), gross=("gross_sales", "sum"))
    )
    seg_disc["discount_rate_pct"] = seg_disc["disc"] / seg_disc["gross"] * 100.0

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    sns.barplot(data=cat_ret, x="return_rate_pct", y="product_category", color=CORAL, ax=axes[0])
    axes[0].set_title("Return Rate (%) by Product Category", fontweight="bold")
    axes[0].set_xlabel("Return Rate (%)")
    axes[0].set_ylabel("Category")

    sns.barplot(data=seg_disc, x="segment_name", y="discount_rate_pct", color=TEAL, ax=axes[1])
    axes[1].set_title("Average Discount Rate (%) by Customer Segment", fontweight="bold")
    axes[1].set_xlabel("Customer Segment")
    axes[1].set_ylabel("Discount Rate (%)")
    fig.tight_layout()
    p3 = CHARTS_DIR / "03_return_and_discount_rates.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(str(p3))

    # 4. Distribution of Gross Sales Split by Outcome (Completed vs Returned)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.histplot(data=fulfilled, x="gross_sales", hue="order_status", bins=35, kde=True, palette={"Completed": NAVY, "Returned": CORAL}, ax=axes[0])
    axes[0].set_title("Order Gross Sales Distribution by Outcome", fontweight="bold")
    axes[0].set_xlabel("Gross Sales ($)")
    axes[0].set_xlim(0, 1800)

    sns.boxplot(data=fulfilled, x="order_status", y="gross_sales", hue="order_status", legend=False, palette={"Completed": TEAL, "Returned": CORAL}, ax=axes[1])
    axes[1].set_title("Gross Sales Box Plot: Completed vs Returned", fontweight="bold")
    axes[1].set_xlabel("Order Status")
    axes[1].set_ylabel("Gross Sales ($)")
    axes[1].set_ylim(0, 1800)
    fig.tight_layout()
    p4 = CHARTS_DIR / "04_sales_distribution_by_outcome.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved.append(str(p4))

    # 5. Top 5 vs Bottom 5 Product SKUs Ranking
    sku_net = (
        completed.groupby("product_name", as_index=False)["net_sales"]
        .sum()
        .sort_values("net_sales", ascending=False)
    )
    tb = pd.concat([sku_net.head(5).assign(tier="Top 5"), sku_net.tail(5).assign(tier="Bottom 5")]).sort_values("net_sales", ascending=True)
    colors = [TEAL if t == "Top 5" else CORAL for t in tb["tier"]]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.barh(tb["product_name"], tb["net_sales"] / 1e3, color=colors)
    ax.set_xlabel("Completed Net Sales ($ Thousands)")
    ax.set_title("Top 5 vs Bottom 5 Product SKUs by Net Sales", fontweight="bold", pad=12)
    fig.tight_layout()
    p5 = CHARTS_DIR / "05_top_bottom_products_ranking.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    saved.append(str(p5))

    # 6. Two-Dimension Relationship Heatmap (Region x Sales Channel Net Sales $K)
    reg_chan_pivot = (
        completed.pivot_table(index="region_name", columns="sales_channel", values="net_sales", aggfunc="sum")
        / 1e3
    )
    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    sns.heatmap(reg_chan_pivot, annot=True, fmt=".1f", cmap="YlGnBu", linewidths=0.5, ax=ax)
    ax.set_title("Completed Net Sales ($K) Heatmap: Region x Sales Channel", fontweight="bold", pad=12)
    ax.set_xlabel("Sales Channel")
    ax.set_ylabel("Region")
    fig.tight_layout()
    p6 = CHARTS_DIR / "06_region_channel_heatmap.png"
    fig.savefig(p6, dpi=150)
    plt.close(fig)
    saved.append(str(p6))

    # 7. Rep Seniority Tier & Promo Impact View
    rep_agg = (
        completed.groupby("rep_tier", as_index=False)
        .agg(aov=("gross_sales", "mean"), avg_days=("fulfillment_days", "mean"))
    )
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    sns.barplot(data=rep_agg, x="rep_tier", y="aov", order=["Senior", "Mid-Level", "Associate"], color=NAVY, ax=axes[0])
    axes[0].set_title("Average Order Value ($) by Rep Seniority Tier", fontweight="bold")
    axes[0].set_xlabel("Sales Rep Tier")
    axes[0].set_ylabel("AOV ($)")

    sns.barplot(data=rep_agg, x="rep_tier", y="avg_days", order=["Senior", "Mid-Level", "Associate"], color=AMBER, ax=axes[1])
    axes[1].set_title("Average Fulfillment Days by Rep Seniority Tier", fontweight="bold")
    axes[1].set_xlabel("Sales Rep Tier")
    axes[1].set_ylabel("Fulfillment Days")
    fig.tight_layout()
    p7 = CHARTS_DIR / "07_rep_tier_performance.png"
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
    print(f"Saved synthetic KPIs to {REPORTS_DIR / 'kpis.json'}")
    print(f"Generated {len(charts)} charts in {CHARTS_DIR}")
    print(json.dumps({k: v for k, v in kpis.items() if k != "monthly_trend"}, indent=2))


if __name__ == "__main__":
    main()
