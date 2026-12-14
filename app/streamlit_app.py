"""Interactive Streamlit Dashboard for Synthetic Sales Performance Analytics (2024–2025)."""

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
    """Load cleaned synthetic Star Schema CSVs from data/clean/ via relative paths."""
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
    df["full_date"] = pd.to_datetime(df["full_date"])

    dq_path = REPORTS_DIR / "data_quality_log.csv"
    dq_df = pd.read_csv(dq_path) if dq_path.exists() else None
    return df, dq_df


def main() -> None:
    st.title("Sales Performance Dashboard — OmniRetail Commerce")
    st.caption(
        "Data Source: Cleaned 24-month synthetic Star Schema (`data/clean/`, `RANDOM_SEED = 42`, "
        "Jan 2024 – Dec 2025; 14,755 validated orders across Completed, Returned, Pending, and Cancelled statuses)."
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
        "Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    else:
        start_dt, end_dt = pd.Timestamp(min_date), pd.Timestamp(max_date)

    regions = sorted(df["region_name"].dropna().unique().tolist())
    sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

    channels = sorted(df["sales_channel"].dropna().unique().tolist())
    sel_channels = st.sidebar.multiselect("Sales Channel", channels, default=channels)

    categories = sorted(df["product_category"].dropna().unique().tolist())
    sel_categories = st.sidebar.multiselect("Product Category", categories, default=categories)

    segments = sorted(df["segment_name"].dropna().unique().tolist())
    sel_segments = st.sidebar.multiselect("Customer Segment", segments, default=segments)

    statuses = sorted(df["order_status"].dropna().unique().tolist())
    sel_statuses = st.sidebar.multiselect("Order Status", statuses, default=statuses)

    filtered = df[
        (df["full_date"] >= start_dt)
        & (df["full_date"] <= end_dt)
        & (df["region_name"].isin(sel_regions))
        & (df["sales_channel"].isin(sel_channels))
        & (df["product_category"].isin(sel_categories))
        & (df["segment_name"].isin(sel_segments))
        & (df["order_status"].isin(sel_statuses))
    ].copy()

    if filtered.empty:
        st.warning("No orders match your current filter selection. Adjust one or more sidebar filters.")
        st.stop()

    # ---------------- Dynamic KPI Computation ----------------
    total_orders = int(filtered["sales_id"].nunique())
    completed = filtered[filtered["order_status"] == "Completed"]
    returned = filtered[filtered["order_status"] == "Returned"]
    fulfilled_cnt = int(len(completed) + len(returned))

    net_sales = float(completed["net_sales"].sum()) if not completed.empty else 0.0
    gross_sales = float(completed["gross_sales"].sum()) if not completed.empty else 0.0
    discount_sum = float(completed["discount_amount"].sum()) if not completed.empty else 0.0
    aov = gross_sales / len(completed) if len(completed) else 0.0
    return_rate = (len(returned) / fulfilled_cnt * 100.0) if fulfilled_cnt else 0.0
    disc_rate = (discount_sum / gross_sales * 100.0) if gross_sales else 0.0
    avg_days = float(filtered["fulfillment_days"].dropna().mean()) if filtered["fulfillment_days"].notna().any() else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Completed Net Sales", f"${net_sales:,.2f}")
    k2.metric("Completed Gross Sales", f"${gross_sales:,.2f}")
    k3.metric("Total Valid Orders", f"{total_orders:,}", f"{len(completed):,} Completed")
    k4.metric("Average Order Value", f"${aov:,.2f}", f"Discount: {disc_rate:.2f}%")
    k5.metric("Fulfilled Return Rate", f"{return_rate:.2f}%", f"Avg Ship: {avg_days:.2f} days")

    # ---------------- Dynamic Insights Callout ----------------
    if not completed.empty:
        cat_totals = (
            completed.groupby("product_category", as_index=False)["net_sales"]
            .sum()
            .sort_values("net_sales", ascending=False)
        )
        top_cat = cat_totals.iloc[0]["product_category"]
        top_cat_val = float(cat_totals.iloc[0]["net_sales"])
        top_cat_share = (top_cat_val / net_sales * 100.0) if net_sales else 0.0

        chan_totals = (
            completed.groupby("sales_channel", as_index=False)["net_sales"]
            .sum()
            .sort_values("net_sales", ascending=False)
        )
        top_chan = chan_totals.iloc[0]["sales_channel"]
        top_chan_val = float(chan_totals.iloc[0]["net_sales"])

        monthly = (
            completed.groupby(["year_num", "month_num", "year_month"], as_index=False)
            .agg(net_sales=("net_sales", "sum"), gross_sales=("gross_sales", "sum"), orders=("sales_id", "count"))
            .sort_values(["year_num", "month_num"])
        )
        peak_row = monthly.loc[monthly["net_sales"].idxmax()]

        st.info(
            f"**Dynamic Insights (Synthetic Filtered View):** Across **{total_orders:,}** valid orders "
            f"(**{len(completed):,}** Completed), **{top_cat}** leads categories with **${top_cat_val:,.2f}** Net Sales "
            f"(**{top_cat_share:.2f}%** share), **{peak_row['year_month']}** is the peak month "
            f"(**${peak_row['net_sales']:,.2f}**), and **{top_chan}** leads channels (**${top_chan_val:,.2f}**)."
        )
    else:
        cat_totals = pd.DataFrame(columns=["product_category", "net_sales"])
        monthly = pd.DataFrame(columns=["year_month", "net_sales", "gross_sales", "orders"])
        st.info(
            f"**Dynamic Insights:** Selection contains **{total_orders:,}** non-completed orders "
            f"(no realized Completed Net Sales under current status filter)."
        )

    # ---------------- Section Views ----------------
    if section == "Overview":
        c1, c2 = st.columns(2)
        with c1:
            if not monthly.empty:
                fig_trend = px.line(
                    monthly,
                    x="year_month",
                    y=["gross_sales", "net_sales"],
                    markers=True,
                    title="Monthly Completed Gross vs Net Sales Trend",
                    labels={"value": "Sales ($)", "year_month": "Month", "variable": "Metric"},
                    color_discrete_sequence=["#1F4E78", "#00A896"],
                )
                st.plotly_chart(fig_trend, width="stretch")
            else:
                st.info("Select `Completed` status to view realized monthly revenue trends.")
        with c2:
            if not cat_totals.empty:
                fig_cat = px.bar(
                    cat_totals.sort_values("net_sales", ascending=True),
                    x="net_sales",
                    y="product_category",
                    orientation="h",
                    title="Completed Net Sales by Product Category",
                    labels={"net_sales": "Net Sales ($)", "product_category": "Category"},
                    color_discrete_sequence=["#2E75B6"],
                )
                st.plotly_chart(fig_cat, width="stretch")
            else:
                st.info("Select `Completed` status to view category Net Sales.")

        c3, c4 = st.columns(2)
        with c3:
            status_counts = filtered["order_status"].value_counts().reset_index()
            status_counts.columns = ["order_status", "orders"]
            fig_status = px.pie(
                status_counts,
                names="order_status",
                values="orders",
                hole=0.45,
                title="Order Lifecycle Status Distribution",
                color_discrete_sequence=["#1F4E78", "#E74C3C", "#F39C12", "#64748B"],
            )
            st.plotly_chart(fig_status, width="stretch")
        with c4:
            if not completed.empty:
                fig_hist = px.histogram(
                    completed,
                    x="gross_sales",
                    nbins=35,
                    title="Distribution of Completed Gross Sales ($)",
                    labels={"gross_sales": "Gross Sales ($)"},
                    color_discrete_sequence=["#00A896"],
                )
                st.plotly_chart(fig_hist, width="stretch")
            else:
                st.info("Select `Completed` status to view Gross Sales distribution.")

    elif section == "Performance & Drivers":
        fulfilled = filtered[filtered["order_status"].isin(["Completed", "Returned"])]
        c1, c2 = st.columns(2)
        with c1:
            if not fulfilled.empty:
                ret_cat = (
                    fulfilled.groupby("product_category", as_index=False)
                    .agg(
                        returned=("order_status", lambda s: (s == "Returned").sum()),
                        total=("order_status", "count"),
                    )
                )
                ret_cat["return_rate_pct"] = ret_cat["returned"] / ret_cat["total"] * 100.0
                fig_ret = px.bar(
                    ret_cat.sort_values("return_rate_pct", ascending=True),
                    x="return_rate_pct",
                    y="product_category",
                    orientation="h",
                    title="Fulfilled Return Rate (%) by Product Category",
                    labels={"return_rate_pct": "Return Rate (%)", "product_category": "Category"},
                    color_discrete_sequence=["#E74C3C"],
                )
                st.plotly_chart(fig_ret, width="stretch")
            else:
                st.info("No Completed/Returned orders in current filter.")
        with c2:
            if not completed.empty:
                rep_perf = (
                    completed.groupby("rep_tier", as_index=False)
                    .agg(net_sales=("net_sales", "sum"), avg_days=("fulfillment_days", "mean"))
                )
                fig_rep = px.bar(
                    rep_perf,
                    x="rep_tier",
                    y="avg_days",
                    color="net_sales",
                    title="Average Fulfillment Days by Sales Rep Seniority Tier",
                    labels={"rep_tier": "Rep Tier", "avg_days": "Avg Fulfillment Days"},
                )
                st.plotly_chart(fig_rep, width="stretch")
            else:
                st.info("Select `Completed` status to view rep fulfillment metrics.")

    elif section == "Segments & Geography":
        c1, c2 = st.columns(2)
        with c1:
            if not completed.empty:
                reg_chan = completed.pivot_table(
                    index="region_name",
                    columns="sales_channel",
                    values="net_sales",
                    aggfunc="sum",
                ).fillna(0)
                fig_hm = px.imshow(
                    reg_chan,
                    text_auto=".0f",
                    color_continuous_scale="YlGnBu",
                    title="Completed Net Sales ($) Heatmap: Region x Sales Channel",
                )
                st.plotly_chart(fig_hm, width="stretch")
            else:
                st.info("Select `Completed` status to view Region x Channel heatmap.")
        with c2:
            if not completed.empty:
                seg_df = (
                    completed.groupby("segment_name", as_index=False)
                    .agg(net_sales=("net_sales", "sum"), aov=("gross_sales", "mean"))
                )
                fig_seg = px.bar(
                    seg_df,
                    x="segment_name",
                    y="aov",
                    color="net_sales",
                    title="Average Order Value ($) by Customer Segment",
                    labels={"segment_name": "Segment", "aov": "Average Order Value ($)"},
                )
                st.plotly_chart(fig_seg, width="stretch")
            else:
                st.info("Select `Completed` status to view segment AOV.")

    else:  # Data & Quality
        st.subheader("Filtered Orders Table (Up to 1,000 Rows Displayed)")
        display_cols = [
            "sales_id",
            "full_date",
            "order_status",
            "product_category",
            "product_name",
            "region_name",
            "state_or_city",
            "sales_channel",
            "segment_name",
            "sales_representative",
            "quantity",
            "gross_sales",
            "discount_amount",
            "net_sales",
            "fulfillment_days",
        ]
        st.dataframe(filtered[display_cols].head(1000), width="stretch")

        csv_bytes = filtered[display_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"Download Filtered CSV ({len(filtered):,} rows)",
            data=csv_bytes,
            file_name="filtered_synthetic_sales.csv",
            mime="text/csv",
        )

        if dq_df is not None:
            st.subheader("Data Quality Audit Log (Matches Injected Issues Manifest)")
            st.dataframe(dq_df, width="stretch")


if __name__ == "__main__":
    main()
