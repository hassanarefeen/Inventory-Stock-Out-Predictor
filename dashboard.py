import io

import pandas as pd
import plotly.express as px
import streamlit as st

from app.data_loader import load_sales_history, load_inventory_snapshot
from app.forecasting import build_forecast_table
from app.risk_engine import add_risk_and_reorder

st.set_page_config(page_title="Inventory Stock-Out Predictor", layout="wide")

RISK_COLORS = {"High": "#e63946", "Medium": "#f4a300", "Low": "#2a9d8f"}


def risk_badge(risk: str) -> str:
    color = RISK_COLORS.get(risk, "#999")
    return f'<span style="background:{color}; color:white; padding:3px 10px; border-radius:12px; font-size:13px; font-weight:600;">{risk}</span>'


st.title("📦 Inventory Stock-Out Predictor")
st.caption("Predicts which products are at risk of running out of stock, and when to reorder.")

# --- Data source selection ---
with st.sidebar:
    st.header("Data Source")
    data_mode = st.radio("Use", ["Sample data", "Upload my own CSVs"], index=0)

    sales_df = None
    inventory_df = None

    if data_mode == "Sample data":
        try:
            sales_df = load_sales_history("data/sales_history.csv")
            inventory_df = load_inventory_snapshot("data/inventory_snapshot.csv")
        except FileNotFoundError:
            st.error("Sample data not found. Run `python generate_sample_data.py` first.")
    else:
        sales_file = st.file_uploader("sales_history.csv", type="csv")
        inventory_file = st.file_uploader("inventory_snapshot.csv", type="csv")
        if sales_file and inventory_file:
            try:
                sales_df = load_sales_history(io.BytesIO(sales_file.getvalue()))
                inventory_df = load_inventory_snapshot(io.BytesIO(inventory_file.getvalue()))
            except ValueError as e:
                st.error(str(e))

    st.divider()
    st.header("Filters")
    risk_filter = st.multiselect("Risk level", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])

if sales_df is None or inventory_df is None:
    st.info("Load data from the sidebar to see the dashboard.")
    st.stop()

# --- Build forecast + risk table ---
forecast_df = build_forecast_table(sales_df, inventory_df)
result_df = add_risk_and_reorder(forecast_df)
result_df = result_df[result_df["risk_level"].isin(risk_filter)]

# --- Summary metrics ---
col1, col2, col3 = st.columns(3)
col1.metric("High risk products", (result_df["risk_level"] == "High").sum())
col2.metric("Medium risk products", (result_df["risk_level"] == "Medium").sum())
col3.metric("Low risk products", (result_df["risk_level"] == "Low").sum())

st.divider()

# --- Main table ---
st.subheader("Product Risk Overview")

display_df = result_df.copy()
display_df["Risk"] = display_df["risk_level"].apply(risk_badge)
display_df["Stock-out Date"] = display_df["stockout_date"].apply(
    lambda d: d.strftime("%Y-%m-%d") if pd.notna(d) else "N/A"
)
display_df["Reorder By"] = display_df["reorder_date"].apply(
    lambda d: d.strftime("%Y-%m-%d") if pd.notna(d) else "N/A"
)
display_df["Product"] = display_df.apply(
    lambda r: f"{r['product_name']} ⚠️" if r.get("is_cold_start") else r["product_name"],
    axis=1,
)

table_cols = {
    "product_id": "ID",
    "Product": "Product",
    "current_stock": "Current Stock",
    "avg_daily_demand": "Avg Daily Sales",
    "days_until_stockout": "Days Left",
    "Stock-out Date": "Stock-out Date",
    "Reorder By": "Reorder By",
    "Risk": "Risk",
}
display_df = display_df.rename(columns=table_cols)[list(table_cols.values())]

st.markdown(
    display_df.to_html(escape=False, index=False),
    unsafe_allow_html=True,
)

if result_df["is_cold_start"].any():
    st.caption("⚠️ = no sales history yet; demand estimated from the company-wide average as a placeholder.")

st.divider()

# --- Product detail chart ---
st.subheader("Product Sales Trend")
selected_product = st.selectbox(
    "Select a product to inspect",
    options=result_df["product_id"] + " — " + result_df["product_name"],
)

if selected_product:
    pid = selected_product.split(" — ")[0]
    product_history = sales_df[sales_df["product_id"] == pid].sort_values("date")

    fig = px.line(
        product_history, x="date", y="units_sold",
        title=f"Daily units sold: {selected_product}",
        markers=True,
    )
    fig.update_layout(xaxis_title="Date", yaxis_title="Units Sold", height=400)
    st.plotly_chart(fig, use_container_width=True)

    product_row = result_df[result_df["product_id"] == pid].iloc[0]
    st.write(
        f"**Current stock:** {int(product_row['current_stock'])} units &nbsp;|&nbsp; "
        f"**Avg daily demand:** {product_row['avg_daily_demand']} units/day &nbsp;|&nbsp; "
        f"**Lead time:** {int(product_row['lead_time_days'])} days"
    )
