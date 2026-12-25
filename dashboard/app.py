
import streamlit as st
import pandas as pd
import numpy as np
import json
import plotly.express as px
import plotly.io as pio

pio.templates["zippto"] = pio.templates["plotly_dark"]
pio.templates["zippto"].layout.paper_bgcolor = "#151f36"
pio.templates["zippto"].layout.plot_bgcolor = "#151f36"
pio.templates["zippto"].layout.font.color = "#e2e8f0"
pio.templates["zippto"].layout.xaxis.gridcolor = "#354467"
pio.templates["zippto"].layout.yaxis.gridcolor = "#354467"

pio.templates.default = "zippto"

# Page configuration
st.set_page_config(
    page_title="Zippto Night Owl Dashboard",
    page_icon="🌙",
    layout="wide"
)
st.markdown("""
<style>

/* Main background */
.stApp {
    background: linear-gradient(135deg, #0b1020, #111a32, #17152d);
    color: #f1f5f9;
}

/* Page spacing */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

/* Headings */
h1 {
    color: #ffffff !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #e2e8f0 !important;
}

/* KPI cards */
[data-testid="stMetric"] {
    background: linear-gradient(145deg, #1c2945, #20213d);
    border: 1px solid #354467;
    padding: 20px;
    border-radius: 16px;
    box-shadow: 0 6px 20px rgba(0,0,0,0.25);
}

[data-testid="stMetricLabel"] {
    color: #a5b4fc !important;
}

[data-testid="stMetricValue"] {
    color: #ffffff !important;
}

/* Charts */
[data-testid="stPlotlyChart"] {
    background: #151f36;
    border: 1px solid #2c3b5d;
    border-radius: 16px;
    padding: 12px;
    margin-bottom: 20px;
}

/* Tables */
[data-testid="stDataFrame"] {
    border: 1px solid #354467;
    border-radius: 12px;
}

/* Alerts */
[data-testid="stAlert"] {
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)

# Project data pathfrom pathlib import Path
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "raw"

# Load datasets
orders = pd.read_csv(DATA_PATH / "orders.csv")
customers = pd.read_csv(DATA_PATH / "customers.csv")
stores = pd.read_csv(DATA_PATH / "stores.csv")
riders = pd.read_csv(DATA_PATH / "riders.csv")

experiment_assignment = pd.read_csv(
    DATA_PATH / "experiment_assignment.csv"
)

rider_cost = pd.read_csv(DATA_PATH / "cost_rider_by_hour.csv")

with open(DATA_PATH / "cost_sheet.json", "r") as f:
    costs = json.load(f)

st.title("🌙 Zippto Night Owl")
st.subheader("Night Operations Performance Dashboard")

st.success("All datasets loaded successfully!")

# -----------------------------
# DATA CLEANING AND PREPARATION
# -----------------------------

# Create a copy of orders
clean = orders.copy()

# Remove duplicate records
clean = clean.drop_duplicates()
clean = clean.drop_duplicates(subset="order_id")

# Standardize city names
city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

clean["city"] = (
    clean["city"].str.strip().str.lower().map(city_map)
)

# Correct timestamps
utc_time = pd.Series(
    pd.NaT, index=clean.index, dtype="datetime64[ns, UTC]"
)

legacy = clean["source_system"] == "legacy_pos"
app = clean["source_system"] == "app"

utc_time.loc[legacy] = pd.to_datetime(
    clean.loc[legacy, "created_at"],
    utc=True,
    errors="coerce"
)

app_time = pd.to_datetime(
    clean.loc[app, "created_at"],
    format="mixed",
    errors="coerce"
)

utc_time.loc[app] = (
    app_time.dt.tz_localize("Asia/Kolkata")
    .dt.tz_convert("UTC")
)

clean["created_at"] = utc_time.dt.tz_convert("Asia/Kolkata")

# Filter valid delivered orders since launch
launch_date = pd.Timestamp(
    "2026-09-28", tz="Asia/Kolkata"
)

final_orders = clean[
    (clean["created_at"] >= launch_date) &
    (clean["status"] == "DELIVERED") &
    (clean["is_test"] == False)
].copy()

# Extract hour and day/night category
final_orders["hour"] = final_orders["created_at"].dt.hour

final_orders["hour_band"] = np.where(
    final_orders["hour"] < 4,
    "Night",
    "Day"
)

st.success("Data cleaning and preparation completed!")

st.write("Clean unique orders:", len(clean))
st.write("Delivered orders since launch:", len(final_orders))

# -----------------------------
# KPI CALCULATIONS
# -----------------------------

# Total orders and GMV
total_orders = len(final_orders)
total_gmv = final_orders["gmv"].sum()
aov = total_gmv / total_orders

# Night and day orders
night_orders = final_orders[
    final_orders["hour_band"] == "Night"
].copy()

day_orders = final_orders[
    final_orders["hour_band"] == "Day"
].copy()

night_share = len(night_orders) / total_orders * 100

# Night repeat customer rate
night_customer_orders = (
    night_orders.groupby("customer_id")["order_id"].count()
)

night_repeat_rate = (
    (night_customer_orders >= 2).sum()
    / len(night_customer_orders) * 100
)

# Contribution margin calculation
margin_data = final_orders.merge(
    rider_cost, on="hour", how="left"
)

margin_data["net_revenue"] = (
    costs["gross_margin_on_goods"]
    * (margin_data["gmv"] - margin_data["discount"])
    + margin_data["delivery_fee"]
)

margin_data["packaging_cost"] = (
    costs["packaging_cost_per_order"]
)

margin_data["rider_cost"] = (
    margin_data["rider_cost_per_order"]
)

# Night store fixed cost
night_dates = pd.date_range(
    start=final_orders["created_at"].min().normalize(),
    end=final_orders["created_at"].max().normalize(),
    freq="D"
)

number_of_nights = len(night_dates)

night_stores = stores[stores["night_enabled"] == True]

night_store_cost = (
    len(night_stores)
    * number_of_nights
    * costs["night_store_cost_per_store_per_night_inr"]
)

# Total contribution margin
night_net_revenue = night_orders.merge(
    rider_cost, on="hour", how="left"
)

night_net_revenue["net_revenue"] = (
    costs["gross_margin_on_goods"]
    * (night_net_revenue["gmv"] - night_net_revenue["discount"])
    + night_net_revenue["delivery_fee"]
)

night_cm = (
    night_net_revenue["net_revenue"].sum()
    - night_net_revenue["rider_cost_per_order"].sum()
    - len(night_orders) * costs["packaging_cost_per_order"]
    - night_store_cost
)

night_cm_per_order = night_cm / len(night_orders)

# On-time delivery rate
on_time_orders = (
    final_orders["delivered_minutes"]
    <= final_orders["promised_minutes"]
)

on_time_rate = on_time_orders.mean() * 100


# -----------------------------
# DISPLAY KPI CARDS
# -----------------------------

st.divider()
st.header("Business Performance Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Total Orders", f"{total_orders:,}")
col2.metric("Total GMV", f"₹{total_gmv:,.0f}")
col3.metric("Average Order Value", f"₹{aov:,.2f}")

col4, col5, col6 = st.columns(3)

col4.metric("Night Order Share", f"{night_share:.2f}%")
col5.metric("Night Repeat Rate", f"{night_repeat_rate:.2f}%")
col6.metric("Night CM / Order", f"₹{night_cm_per_order:,.2f}")

# -----------------------------
# DAY VS NIGHT COMPARISON
# -----------------------------

st.divider()
st.header("Day vs Night Performance")

# Calculate performance summary
comparison = margin_data.groupby("hour_band").agg(
    total_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum")
)

# Add fixed store cost to Night only
comparison["store_cost"] = 0
comparison.loc["Night", "store_cost"] = night_store_cost

comparison["total_cm"] = (
    comparison["net_revenue"]
    - comparison["rider_cost"]
    - comparison["packaging_cost"]
    - comparison["store_cost"]
)

comparison["aov"] = (
    comparison["total_gmv"] / comparison["total_orders"]
)

comparison["cm_per_order"] = (
    comparison["total_cm"] / comparison["total_orders"]
)

comparison = comparison.reindex(["Day", "Night"])

# Chart 1: Order volume
fig_orders = px.bar(
    comparison.reset_index(),
    x="hour_band",
    y="total_orders",
    color="hour_band",
    title="Day vs Night Order Volume",
    labels={
        "hour_band": "Time Period",
        "total_orders": "Number of Orders"
    },
    text_auto=True
)

st.plotly_chart(
    fig_orders,
    use_container_width=True,
    theme=None,
    config={"displayModeBar": False}
)

# Chart 2: Average Order Value
fig_aov = px.bar(
    comparison.reset_index(),
    x="hour_band",
    y="aov",
    color="hour_band",
    title="Day vs Night Average Order Value",
    labels={
        "hour_band": "Time Period",
        "aov": "Average Order Value (₹)"
    },
    text_auto=".2f"
)

st.plotly_chart(
    fig_aov,
    use_container_width=True,
    theme=None,
    config={"displayModeBar": False}
)

# Chart 3: Contribution Margin per Order
fig_cm = px.bar(
    comparison.reset_index(),
    x="hour_band",
    y="cm_per_order",
    color="hour_band",
    title="Day vs Night Contribution Margin per Order",
    labels={
        "hour_band": "Time Period",
        "cm_per_order": "Contribution Margin per Order (₹)"
    },
    text_auto=".2f"
)

st.plotly_chart(fig_cm, use_container_width=True)

# Display detailed comparison table
st.subheader("Detailed Performance Comparison")

st.dataframe(
    comparison[
        ["total_orders", "total_gmv", "aov", "total_cm", "cm_per_order"]
    ].round(2),
    use_container_width=True
)

# -----------------------------
# CITY-WISE NIGHT PERFORMANCE
# -----------------------------

st.divider()
st.header("City-wise Night Performance")

# Select only night orders
city_night = margin_data[
    margin_data["hour_band"] == "Night"
].copy()

# Calculate night orders and variable costs by city
city_summary = city_night.groupby("city").agg(
    night_orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum")
)

# Allocate fixed store costs equally across four cities
city_store_cost = (
    len(night_stores) / 4
    * number_of_nights
    * costs["night_store_cost_per_store_per_night_inr"]
)

city_summary["store_cost"] = city_store_cost

# Calculate contribution margin
city_summary["total_cm"] = (
    city_summary["net_revenue"]
    - city_summary["rider_cost"]
    - city_summary["packaging_cost"]
    - city_summary["store_cost"]
)

city_summary["cm_per_order"] = (
    city_summary["total_cm"]
    / city_summary["night_orders"]
)

# Sort cities by contribution margin per order
city_summary = city_summary.sort_values(
    "cm_per_order"
)

# Chart 1: Contribution margin per order
fig_city_cm = px.bar(
    city_summary.reset_index(),
    x="city",
    y="cm_per_order",
    color="cm_per_order",
    color_continuous_scale="RdYlGn",
    title="Night Contribution Margin per Order by City",
    labels={
        "city": "City",
        "cm_per_order": "CM per Order (₹)"
    },
    text_auto=".2f"
)

st.plotly_chart(
    fig_city_cm,
    use_container_width=True
)

# Chart 2: Night order volume
fig_city_orders = px.bar(
    city_summary.reset_index(),
    x="city",
    y="night_orders",
    color="city",
    title="Night Order Volume by City",
    labels={
        "city": "City",
        "night_orders": "Night Orders"
    },
    text_auto=True
)

st.plotly_chart(
    fig_city_orders,
    use_container_width=True
)

# Display city performance table
st.subheader("City Performance Details")

st.dataframe(
    city_summary.round(2),
    use_container_width=True
)

# Identify worst-performing city
worst_city = city_summary["cm_per_order"].idxmin()
worst_cm = city_summary["cm_per_order"].min()

st.warning(
    f"Worst-performing city: {worst_city} "
    f"(CM per order: ₹{worst_cm:.2f})"
)

# -----------------------------
# WEEKLY PERFORMANCE TRENDS
# -----------------------------

st.divider()
st.header("Weekly Performance Trends")

# Create a copy of the delivered orders
weekly_data = final_orders.copy()

# Extract week start date
weekly_data["week_start"] = (
    weekly_data["created_at"]
    .dt.tz_localize(None)
    .dt.to_period("W-SUN")
    .dt.start_time
)

# Calculate weekly performance
weekly_summary = weekly_data.groupby(
    ["week_start", "hour_band"]
).agg(
    total_orders=("order_id", "count"),
    total_gmv=("gmv", "sum")
).reset_index()

# Chart 1: Weekly order volume
fig_weekly_orders = px.line(
    weekly_summary,
    x="week_start",
    y="total_orders",
    color="hour_band",
    markers=True,
    title="Weekly Order Volume: Day vs Night",
    labels={
        "week_start": "Week",
        "total_orders": "Number of Orders",
        "hour_band": "Time Period"
    }
)

st.plotly_chart(
    fig_weekly_orders,
    use_container_width=True
)

# Chart 2: Weekly GMV
fig_weekly_gmv = px.line(
    weekly_summary,
    x="week_start",
    y="total_gmv",
    color="hour_band",
    markers=True,
    title="Weekly GMV Trend: Day vs Night",
    labels={
        "week_start": "Week",
        "total_gmv": "GMV (₹)",
        "hour_band": "Time Period"
    }
)

st.plotly_chart(
    fig_weekly_gmv,
    use_container_width=True
)

# Display weekly performance table
st.subheader("Weekly Performance Details")

st.dataframe(
    weekly_summary,
    use_container_width=True
)

# -----------------------------
# EXPERIMENT ANALYSIS
# -----------------------------

st.divider()
st.header("Free Delivery Experiment Analysis")

# Select night orders
experiment_night = margin_data[
    margin_data["hour_band"] == "Night"
].copy()

# Allocate fixed night store cost across night orders
fixed_cost_per_order = (
    night_store_cost / len(experiment_night)
)

# Calculate customer-level metrics
customer_metrics = experiment_night.groupby(
    "customer_id"
).agg(
    night_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum")
)

customer_metrics["contribution_margin"] = (
    customer_metrics["net_revenue"]
    - customer_metrics["rider_cost"]
    - customer_metrics["packaging_cost"]
    - customer_metrics["night_orders"] * fixed_cost_per_order
)

# Merge with all assigned customers
experiment_detail = experiment_assignment.merge(
    customer_metrics,
    on="customer_id",
    how="left"
)

# Customers without night orders get zero
metric_columns = [
    "night_orders",
    "total_gmv",
    "net_revenue",
    "rider_cost",
    "packaging_cost",
    "contribution_margin"
]

experiment_detail[metric_columns] = (
    experiment_detail[metric_columns].fillna(0)
)

# Summarize experiment groups
experiment_summary = experiment_detail.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "count"),
    converted_users=(
        "night_orders",
        lambda x: (x > 0).sum()
    ),
    total_night_orders=("night_orders", "sum"),
    total_gmv=("total_gmv", "sum"),
    total_cm=("contribution_margin", "sum")
)

# Calculate business metrics
experiment_summary["conversion_pct"] = (
    experiment_summary["converted_users"]
    / experiment_summary["assigned_users"] * 100
)

experiment_summary["orders_per_assigned_user"] = (
    experiment_summary["total_night_orders"]
    / experiment_summary["assigned_users"]
)

experiment_summary["orders_per_converted_user"] = (
    experiment_summary["total_night_orders"]
    / experiment_summary["converted_users"]
)

experiment_summary["aov"] = (
    experiment_summary["total_gmv"]
    / experiment_summary["total_night_orders"]
)

experiment_summary["cm_per_order"] = (
    experiment_summary["total_cm"]
    / experiment_summary["total_night_orders"]
)

experiment_summary["cm_per_assigned_user"] = (
    experiment_summary["total_cm"]
    / experiment_summary["assigned_users"]
)

# Chart 1: Conversion rate
fig_conversion = px.bar(
    experiment_summary.reset_index(),
    x="experiment_group",
    y="conversion_pct",
    color="experiment_group",
    title="Night Customer Conversion Rate",
    labels={
        "experiment_group": "Experiment Group",
        "conversion_pct": "Conversion Rate (%)"
    },
    text_auto=".2f"
)

st.plotly_chart(
    fig_conversion,
    use_container_width=True
)

# Chart 2: Orders per assigned user
fig_frequency = px.bar(
    experiment_summary.reset_index(),
    x="experiment_group",
    y="orders_per_assigned_user",
    color="experiment_group",
    title="Night Orders per Assigned Customer",
    labels={
        "experiment_group": "Experiment Group",
        "orders_per_assigned_user": "Orders per Assigned Customer"
    },
    text_auto=".3f"
)

st.plotly_chart(
    fig_frequency,
    use_container_width=True
)

# Chart 3: Contribution margin per assigned user
fig_experiment_cm = px.bar(
    experiment_summary.reset_index(),
    x="experiment_group",
    y="cm_per_assigned_user",
    color="experiment_group",
    title="Contribution Margin per Assigned Customer",
    labels={
        "experiment_group": "Experiment Group",
        "cm_per_assigned_user": "CM per Assigned Customer (₹)"
    },
    text_auto=".2f"
)

st.plotly_chart(
    fig_experiment_cm,
    use_container_width=True
)

# Detailed experiment table
st.subheader("Experiment Performance Details")

st.dataframe(
    experiment_summary.round(2),
    use_container_width=True
)

# -----------------------------
# INTERACTIVE FILTERS
# -----------------------------

st.divider()
st.header("Interactive Data Explorer")

# Prepare data for filtering
explorer_data = final_orders.copy()

explorer_data["week_start"] = (
    explorer_data["created_at"]
    .dt.tz_localize(None)
    .dt.to_period("W-SUN")
    .dt.start_time
)

# Attach experiment group to customer orders
explorer_data = explorer_data.merge(
    experiment_assignment[
        ["customer_id", "experiment_group"]
    ],
    on="customer_id",
    how="left"
)

# Create filter options
col1, col2 = st.columns(2)

with col1:
    selected_city = st.selectbox(
        "Select City",
        ["All"] + sorted(explorer_data["city"].dropna().unique().tolist())
    )

with col2:
    selected_period = st.selectbox(
        "Select Time Period",
        ["All", "Day", "Night"]
    )

col3, col4 = st.columns(2)

week_options = sorted(
    explorer_data["week_start"].dropna().unique()
)

week_labels = {
    "All": "All Weeks"
}

week_labels.update({
    str(pd.Timestamp(w).date()): str(pd.Timestamp(w).date())
    for w in week_options
})

with col3:
    selected_week = st.selectbox(
        "Select Week",
        ["All"] + list(week_labels.keys())[1:]
    )

with col4:
    selected_group = st.selectbox(
        "Select Experiment Group",
        ["All", "control", "free_delivery"]
    )

# Apply filters
filtered_data = explorer_data.copy()

if selected_city != "All":
    filtered_data = filtered_data[
        filtered_data["city"] == selected_city
    ]

if selected_period != "All":
    filtered_data = filtered_data[
        filtered_data["hour_band"] == selected_period
    ]

if selected_week != "All":
    filtered_data = filtered_data[
        filtered_data["week_start"].dt.strftime("%Y-%m-%d")
        == selected_week
    ]

if selected_group != "All":
    filtered_data = filtered_data[
        filtered_data["experiment_group"] == selected_group
    ]

# Display filtered results
st.subheader("Filtered Performance")

st.metric(
    "Orders matching filters",
    f"{len(filtered_data):,}"
)

st.metric(
    "Filtered GMV",
    f"₹{filtered_data['gmv'].sum():,.2f}"
)

# Filtered city/time summary
filtered_summary = filtered_data.groupby(
    "hour_band"
).agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum")
).reset_index()

if not filtered_summary.empty:
    fig_filtered = px.bar(
        filtered_summary,
        x="hour_band",
        y="orders",
        color="hour_band",
        title="Orders for Selected Filters",
        text_auto=True
    )

    st.plotly_chart(
        fig_filtered,
        use_container_width=True
    )

# Detailed order drill-down
st.subheader("Order-Level Details")

st.dataframe(
    filtered_data[
        [
            "order_id",
            "customer_id",
            "city",
            "created_at",
            "hour_band",
            "gmv",
            "status",
            "experiment_group"
        ]
    ].sort_values("created_at", ascending=False),
    use_container_width=True
)

# -----------------------------
# AUTOMATED BUSINESS INSIGHTS
# -----------------------------

st.divider()
st.header("Key Business Insights")

# Overall night performance
st.subheader("1. Night Operations")

if night_cm < 0:
    st.warning(
        f"Night operations are currently loss-making. "
        f"Total contribution margin is ₹{night_cm:,.2f}."
    )
else:
    st.success(
        f"Night operations generate positive contribution margin: "
        f"₹{night_cm:,.2f}."
    )

# City insight
st.subheader("2. City Performance")

st.write(
    f"{worst_city} is the weakest city by night contribution "
    f"margin per order, at ₹{worst_cm:.2f}."
)

# Experiment insight
st.subheader("3. Free Delivery Experiment")

control_cm = experiment_summary.loc[
    "control", "cm_per_assigned_user"
]

free_cm = experiment_summary.loc[
    "free_delivery", "cm_per_assigned_user"
]

if free_cm < control_cm:
    st.warning(
        "Free delivery reduces contribution margin per assigned "
        "customer compared with the control group."
    )
else:
    st.success(
        "Free delivery improves contribution margin per assigned customer."
    )

# Final recommendation
st.subheader("Management Recommendation")

st.info(
    "Do not roll out free delivery universally at night. "
    "Review city-level operating costs and improve night economics "
    "before expanding the service."
)
