"""
Loads and validates sales history + inventory snapshot data.

Expected schema:

sales_history.csv:
    date (YYYY-MM-DD), product_id, product_name, units_sold

inventory_snapshot.csv:
    product_id, product_name, current_stock, lead_time_days, safety_stock_days
"""

import pandas as pd

REQUIRED_SALES_COLUMNS = {"date", "product_id", "product_name", "units_sold"}
REQUIRED_INVENTORY_COLUMNS = {"product_id", "product_name", "current_stock", "lead_time_days", "safety_stock_days"}


def load_sales_history(path_or_buffer) -> pd.DataFrame:
    df = pd.read_csv(path_or_buffer)
    missing = REQUIRED_SALES_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"sales_history.csv is missing required columns: {missing}")

    df["date"] = pd.to_datetime(df["date"])
    df["units_sold"] = pd.to_numeric(df["units_sold"], errors="coerce").fillna(0)
    return df


def load_inventory_snapshot(path_or_buffer) -> pd.DataFrame:
    df = pd.read_csv(path_or_buffer)
    missing = REQUIRED_INVENTORY_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"inventory_snapshot.csv is missing required columns: {missing}")

    for col in ("current_stock", "lead_time_days", "safety_stock_days"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df
