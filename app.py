import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Superstore BI Dashboard", page_icon="📊", layout="wide")


@st.cache_data
def load_data(path: str = "data/superstore.csv") -> pd.DataFrame:
    try:
        df = pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="latin-1")
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
    return df


try:
    df = load_data()
except FileNotFoundError:
    st.error("File not found: data/superstore.csv. Put the CSV inside the data folder next to app.py.")
    st.stop()

st.title("📊 Superstore BI Dashboard")

# ---- Sidebar filters ----
st.sidebar.header("Filters")

min_d, max_d = df["Order Date"].min().date(), df["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", (min_d, max_d), min_value=min_d, max_value=max_d)

regions = st.sidebar.multiselect("Region", sorted(df["Region"].unique()), default=sorted(df["Region"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
segments = st.sidebar.multiselect("Segment", sorted(df["Segment"].unique()), default=sorted(df["Segment"].unique()))

if not (isinstance(date_range, tuple) and len(date_range) == 2):
    st.info("Pick both a start date and an end date.")
    st.stop()

start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
mask = (
    df["Order Date"].between(start, end)
    & df["Region"].isin(regions)
    & df["Category"].isin(categories)
    & df["Segment"].isin(segments)
)
filtered = df[mask]

if filtered.empty:
    st.warning("No data matches the current filters. Try selecting more options.")
    st.stop()

st.success(f"Showing {len(filtered):,} of {len(df):,} order lines")


# ---- KPI cards (latest year vs previous year, inside the current filters) ----
def kpis(d: pd.DataFrame) -> dict:
    sales, profit = d["Sales"].sum(), d["Profit"].sum()
    return {
        "sales": sales,
        "profit": profit,
        "margin": profit / sales * 100 if sales else 0,
        "orders": d["Order ID"].nunique(),
        "discount": d["Discount"].mean() * 100,
    }


latest_year = int(filtered["Order Date"].dt.year.max())
cur = kpis(filtered[filtered["Order Date"].dt.year == latest_year])
prev_df = filtered[filtered["Order Date"].dt.year == latest_year - 1]
prev = kpis(prev_df) if not prev_df.empty else None


def pct_change(c, p):
    return f"{(c - p) / p * 100:+.1f}% YoY" if p else None


st.subheader(f"Key metrics for {latest_year}" + (f" vs {latest_year - 1}" if prev else ""))
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Sales", f"${cur['sales']:,.0f}", pct_change(cur["sales"], prev["sales"]) if prev else None)
c2.metric("Profit", f"${cur['profit']:,.0f}", pct_change(cur["profit"], prev["profit"]) if prev else None)
c3.metric("Margin", f"{cur['margin']:.1f}%", f"{cur['margin'] - prev['margin']:+.1f} pp" if prev else None)
c4.metric("Orders", f"{cur['orders']:,}", pct_change(cur["orders"], prev["orders"]) if prev else None)
c5.metric(
    "Avg discount",
    f"{cur['discount']:.1f}%",
    f"{cur['discount'] - prev['discount']:+.1f} pp" if prev else None,
    delta_color="inverse",
)

# ---- Automated insights ----
st.subheader("Automated insights")
sub_profit = filtered.groupby("Sub-Category")["Profit"].sum().sort_values()
losers = sub_profit[sub_profit < 0]
if losers.empty:
    st.success("No loss-making sub-categories in the current selection.")
else:
    names = ", ".join(f"{n} (-\\${abs(v):,.0f})" for n, v in losers.items())
    st.error(f"⚠️ {len(losers)} sub-categories lose money in this selection: {names}.")

high_disc = filtered[filtered["Discount"] >= 0.30]
if not high_disc.empty:
    hd_profit = high_disc["Profit"].sum()
    share = len(high_disc) / len(filtered) * 100
    if hd_profit < 0:
        st.warning(
            f"Order lines with a discount of 30% or more are {share:.1f}% of the selection "
            f"but lose \\${-hd_profit:,.0f} in total. Consider capping discounts."
        )
    else:
        st.info(f"Order lines with a discount of 30% or more make up {share:.1f}% of the selection and earn \\${hd_profit:,.0f}.")

# ---- Chart 1: monthly sales (bars) + margin % (line) ----
monthly = (
    filtered.groupby(filtered["Order Date"].dt.to_period("M").dt.to_timestamp())
    .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    .reset_index()
)
monthly["Margin %"] = monthly["Profit"] / monthly["Sales"] * 100
fig1 = go.Figure()
fig1.add_bar(x=monthly["Order Date"], y=monthly["Sales"], name="Sales ($)")
fig1.add_scatter(x=monthly["Order Date"], y=monthly["Margin %"], name="Margin %", yaxis="y2", mode="lines+markers")
fig1.update_layout(
    title="Monthly sales and margin %",
    yaxis=dict(title="Sales ($)"),
    yaxis2=dict(title="Margin %", overlaying="y", side="right"),
    legend=dict(orientation="h", y=-0.2),
)

# ---- Chart 2: sub-category ranking colored by margin ----
sub = filtered.groupby("Sub-Category").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).reset_index()
sub["Margin %"] = sub["Profit"] / sub["Sales"] * 100
sub = sub.sort_values("Sales")
fig2 = px.bar(
    sub, x="Sales", y="Sub-Category", orientation="h", color="Margin %",
    color_continuous_scale="RdYlGn", color_continuous_midpoint=0,
    title="Sales by sub-category (color = margin %)",
)

# ---- Chart 3: discount vs profit bubble scatter with OLS trendline ----
st_df = filtered.groupby("State").agg(
    Sales=("Sales", "sum"), Profit=("Profit", "sum"), Discount=("Discount", "mean")
).reset_index()
st_df["Discount %"] = st_df["Discount"] * 100
st_df["Size"] = st_df["Sales"]
fig3 = px.scatter(
    st_df, x="Discount %", y="Profit", size="Size", hover_name="State",
    trendline="ols" if len(st_df) > 2 else None,
    title="Average discount vs profit by state (bubble = sales)",
)

left, right = st.columns(2)
left.plotly_chart(fig1, use_container_width=True)
right.plotly_chart(fig2, use_container_width=True)
st.plotly_chart(fig3, use_container_width=True)

# ---- Download filtered data ----
st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="superstore_filtered.csv",
    mime="text/csv",
)
