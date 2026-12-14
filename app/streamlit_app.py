"""Interactive Sales Performance Dashboard built with Streamlit and Plotly."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Sales Performance Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Load cleaned Star Schema CSVs from data/clean/ using relative paths."""
    fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    dim_prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
    dim_reg = pd.read_csv(CLEAN_DIR / "dim_region.csv")
    dim_seg = pd.read_csv(CLEAN_DIR / "dim_customer_segment.csv")
    dim_rep = pd.read_csv(CLEAN_DIR / "dim_sales_rep.csv")

    df = (
        fact.merge(dim_date, on="date_key", how="left")
        .merge(dim_prod, on="product_id", how="left")
        .merge(dim_reg, on="region_id", how="left")
        .merge(dim_seg, on="segment_id", how="left")
        .merge(dim_rep, on="rep_id", how="left")
    )
    df["full_date"] = pd.to_datetime(df["full_date"])

    dq_path = REPORTS_DIR / "data_quality_log.csv"
    dq_df = pd.read_csv(dq_path) if dq_path.exists() else None
    return df, dq_df


def main() -> None:
    st.title("Sales Performance Dashboard — Retail & E-Commerce")
    st.caption(
        "Data Source: Cleaned Star Schema derived from `data/raw/sales_100k.csv` "
        "(synthetic/Faker-style retail dataset, Jan 1 – Sep 10, 2024; "
        "90,000 validated orders after quarantining 10,000 incomplete null rows)."
    )

    df, dq_df = load_data()

    # ---------------- Sidebar Navigation & Filters ----------------
    st.sidebar.header("Navigation")
    section = st.sidebar.radio(
        "Select Section",
        ["Overview", "Performance & Drivers", "Segments & Geography", "Data & Quality"],
    )

    st.sidebar.markdown("---")
    st.sidebar.header("Filters")

    min_date = df["full_date"].min().date()
    max_date = df["full_date"].max().date()
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    else:
        start_dt, end_dt = pd.Timestamp(min_date), pd.Timestamp(max_date)

    regions = sorted(df["region_group"].dropna().unique().tolist())
    sel_regions = st.sidebar.multiselect("Region Group", regions, default=regions)

    categories = sorted(df["product_category"].dropna().unique().tolist())
    sel_categories = st.sidebar.multiselect("Product Category", categories, default=categories)

    genders = sorted(df["customer_gender"].dropna().unique().tolist())
    sel_genders = st.sidebar.multiselect("Customer Gender", genders, default=genders)

    age_order = ["18-24", "25-34", "35-44", "45-54", "55+"]
    age_groups = [a for a in age_order if a in df["age_group"].unique()]
    sel_ages = st.sidebar.multiselect("Age Group", age_groups, default=age_groups)

    filtered = df[
        (df["full_date"] >= start_dt)
        & (df["full_date"] <= end_dt)
        & (df["region_group"].isin(sel_regions))
        & (df["product_category"].isin(sel_categories))
        & (df["customer_gender"].isin(sel_genders))
        & (df["age_group"].isin(sel_ages))
    ].copy()

    if filtered.empty:
        st.warning("No transactions match your current filter selection. Adjust one or more sidebar filters.")
        st.stop()

    # ---------------- Dynamic KPI Computation ----------------
    total_orders = int(filtered["sales_id"].nunique())
    gross_sales = float(filtered["sales_amount"].sum())
    net_sales = float(filtered["net_sales"].sum())
    total_discount = float(filtered["discount_amount"].sum())
    aov = gross_sales / total_orders if total_orders else 0.0
    disc_rate = (total_discount / gross_sales * 100.0) if gross_sales else 0.0
    active_days = int(filtered["date_key"].nunique())
    daily_run_rate = gross_sales / active_days if active_days else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total Gross Sales", f"${gross_sales:,.2f}")
    k2.metric("Total Net Sales", f"${net_sales:,.2f}")
    k3.metric("Total Orders", f"{total_orders:,}")
    k4.metric("Average Order Value", f"${aov:,.2f}")
    k5.metric("Avg Discount Rate", f"{disc_rate:.2f}%", f"Daily Run-Rate: ${daily_run_rate:,.0f}")

    # ---------------- Dynamic Insights Callout ----------------
    cat_totals = (
        filtered.groupby("product_category", as_index=False)["sales_amount"]
        .sum()
        .sort_values("sales_amount", ascending=False)
    )
    top_cat = cat_totals.iloc[0]["product_category"]
    top_cat_val = cat_totals.iloc[0]["sales_amount"]
    top_cat_share = (top_cat_val / gross_sales * 100.0) if gross_sales else 0.0

    reg_totals = (
        filtered.groupby("region_group", as_index=False)["sales_amount"]
        .sum()
        .sort_values("sales_amount", ascending=False)
    )
    top_reg = reg_totals.iloc[0]["region_group"]
    top_reg_val = reg_totals.iloc[0]["sales_amount"]

    monthly = (
        filtered.groupby(["year_num", "month_num", "year_month"], as_index=False)
        .agg(gross_sales=("sales_amount", "sum"), net_sales=("net_sales", "sum"), orders=("sales_id", "count"))
        .sort_values(["year_num", "month_num"])
    )
    peak_month_row = monthly.loc[monthly["gross_sales"].idxmax()]

    st.info(
        f"**Dynamic Insights (Filtered Selection):** Across **{total_orders:,}** orders, "
        f"**{top_cat}** leads all categories with **${top_cat_val:,.2f}** (**{top_cat_share:.2f}%** share), "
        f"**{peak_month_row['year_month']}** is the peak month (**${peak_month_row['gross_sales']:,.2f}**), "
        f"and **{top_reg}** leads geographic groups (**${top_reg_val:,.2f}**)."
    )

    # ---------------- Section Views ----------------
    if section == "Overview":
        c1, c2 = st.columns(2)
        with c1:
            fig_trend = px.bar(
                monthly,
                x="year_month",
                y=["gross_sales", "net_sales"],
                barmode="group",
                title="Monthly Gross vs Net Sales Trend",
                labels={"value": "Sales ($)", "year_month": "Month", "variable": "Metric"},
                color_discrete_sequence=["#1F4E78", "#00A896"],
            )
            st.plotly_chart(fig_trend, width="stretch")
        with c2:
            top10 = cat_totals.head(10).sort_values("sales_amount", ascending=True)
            fig_top10 = px.bar(
                top10,
                x="sales_amount",
                y="product_category",
                orientation="h",
                title="Top 10 Product Categories by Gross Sales",
                labels={"sales_amount": "Gross Sales ($)", "product_category": "Category"},
                color_discrete_sequence=["#2E75B6"],
            )
            st.plotly_chart(fig_top10, width="stretch")

        c3, c4 = st.columns(2)
        with c3:
            fig_reg = px.bar(
                reg_totals,
                x="region_group",
                y="sales_amount",
                title="Gross Sales by Region Group",
                labels={"sales_amount": "Gross Sales ($)", "region_group": "Region Group"},
                color_discrete_sequence=["#00A896"],
            )
            st.plotly_chart(fig_reg, width="stretch")
        with c4:
            fig_hist = px.histogram(
                filtered,
                x="sales_amount",
                nbins=30,
                title="Distribution of Order Gross Sales ($)",
                labels={"sales_amount": "Sales Amount ($)"},
                color_discrete_sequence=["#1F4E78"],
            )
            st.plotly_chart(fig_hist, width="stretch")

    elif section == "Performance & Drivers":
        cat_drivers = (
            filtered.groupby("product_category", as_index=False)
            .agg(
                orders=("sales_id", "count"),
                gross_sales=("sales_amount", "sum"),
                discount=("discount_amount", "sum"),
                aov=("sales_amount", "mean"),
            )
        )
        cat_drivers["discount_rate_pct"] = (
            cat_drivers["discount"] / cat_drivers["gross_sales"].replace(0, pd.NA) * 100.0
        ).fillna(0.0)

        c1, c2 = st.columns(2)
        with c1:
            fig_scatter = px.scatter(
                cat_drivers,
                x="discount_rate_pct",
                y="aov",
                size="orders",
                hover_name="product_category",
                title="Category Driver View: Discount Rate (%) vs Average Order Value ($)",
                labels={"discount_rate_pct": "Avg Discount Rate (%)", "aov": "Average Order Value ($)"},
                color_discrete_sequence=["#1F4E78"],
            )
            st.plotly_chart(fig_scatter, width="stretch")
        with c2:
            monthly_mom = monthly.copy()
            monthly_mom["mom_pct"] = monthly_mom["gross_sales"].pct_change() * 100.0
            fig_mom = go.Figure(
                go.Bar(
                    x=monthly_mom["year_month"],
                    y=monthly_mom["mom_pct"].fillna(0),
                    marker_color=[
                        "#00A896" if v >= 0 else "#E74C3C" for v in monthly_mom["mom_pct"].fillna(0)
                    ],
                )
            )
            fig_mom.update_layout(
                title="Month-over-Month Gross Sales Growth (%)",
                xaxis_title="Month",
                yaxis_title="MoM Growth (%)",
            )
            st.plotly_chart(fig_mom, width="stretch")

    elif section == "Segments & Geography":
        c1, c2 = st.columns(2)
        with c1:
            seg_pivot = filtered.pivot_table(
                index="age_group",
                columns="customer_gender",
                values="sales_amount",
                aggfunc="mean",
            )
            fig_hm = px.imshow(
                seg_pivot,
                text_auto=".2f",
                color_continuous_scale="YlGnBu",
                title="Average Order Value ($) Heatmap: Age Group vs Gender",
            )
            st.plotly_chart(fig_hm, width="stretch")
        with c2:
            top_localities = (
                filtered.groupby(["region_group", "sales_region"], as_index=False)["sales_amount"]
                .sum()
                .sort_values("sales_amount", ascending=False)
                .head(15)
                .sort_values("sales_amount", ascending=True)
            )
            fig_loc = px.bar(
                top_localities,
                x="sales_amount",
                y="sales_region",
                color="region_group",
                orientation="h",
                title="Top 15 Specific Localities in Filtered Selection",
                labels={"sales_amount": "Gross Sales ($)", "sales_region": "Locality"},
            )
            st.plotly_chart(fig_loc, width="stretch")

    else:  # Data & Quality
        st.subheader("Filtered Transaction Sample (Up to 1,000 Rows Shown)")
        display_cols = [
            "sales_id",
            "full_date",
            "product_category",
            "region_group",
            "sales_region",
            "customer_gender",
            "age_group",
            "sales_amount",
            "discount_amount",
            "net_sales",
            "sales_representative",
        ]
        st.dataframe(filtered[display_cols].head(1000), width="stretch")

        csv_bytes = filtered[display_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"Download Filtered CSV ({len(filtered):,} rows)",
            data=csv_bytes,
            file_name="filtered_sales_data.csv",
            mime="text/csv",
        )

        if dq_df is not None:
            st.subheader("Data Quality Audit Log")
            st.dataframe(dq_df, width="stretch")


if __name__ == "__main__":
    main()
