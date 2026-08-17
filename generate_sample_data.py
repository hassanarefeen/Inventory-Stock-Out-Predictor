"""
Generates a synthetic sales history + inventory snapshot for demo purposes.
Run this once to populate data/ before launching the dashboard, or replace
these CSVs with your own real data (see README for the expected schema).
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

np.random.seed(42)

PRODUCTS = [
    {"product_id": "P001", "product_name": "Wireless Mouse",       "base_demand": 8,  "lead_time_days": 7,  "current_stock": 140},
    {"product_id": "P002", "product_name": "USB-C Cable 1m",       "base_demand": 15, "lead_time_days": 5,  "current_stock": 170},
    {"product_id": "P003", "product_name": "Bluetooth Speaker",    "base_demand": 4,  "lead_time_days": 14, "current_stock": 110},
    {"product_id": "P004", "product_name": "Laptop Stand",         "base_demand": 3,  "lead_time_days": 10, "current_stock": 45},
    {"product_id": "P005", "product_name": "Mechanical Keyboard",  "base_demand": 5,  "lead_time_days": 12, "current_stock": 8},
    {"product_id": "P006", "product_name": "Phone Case (Generic)", "base_demand": 20, "lead_time_days": 6,  "current_stock": 400},
    {"product_id": "P007", "product_name": "HDMI Adapter",         "base_demand": 6,  "lead_time_days": 8,  "current_stock": 5},
    {"product_id": "P008", "product_name": "Webcam 1080p",         "base_demand": 3,  "lead_time_days": 15, "current_stock": 65},
]

DAYS_OF_HISTORY = 90


def generate_sales_history() -> pd.DataFrame:
    end_date = datetime(2026, 8, 17)
    start_date = end_date - timedelta(days=DAYS_OF_HISTORY)
    dates = pd.date_range(start_date, end_date, freq="D")

    rows = []
    for product in PRODUCTS:
        # slight upward or downward trend per product, plus weekly seasonality and noise
        trend_per_day = np.random.uniform(-0.03, 0.05)
        for i, date in enumerate(dates):
            weekday_factor = 1.3 if date.weekday() in (4, 5) else 1.0  # weekend bump
            trend_factor = 1 + trend_per_day * (i / DAYS_OF_HISTORY)
            noise = np.random.poisson(max(product["base_demand"], 1))
            units = max(0, round(noise * weekday_factor * trend_factor))
            rows.append({
                "date": date.strftime("%Y-%m-%d"),
                "product_id": product["product_id"],
                "product_name": product["product_name"],
                "units_sold": units,
            })

    return pd.DataFrame(rows)


def generate_inventory_snapshot() -> pd.DataFrame:
    rows = [
        {
            "product_id": p["product_id"],
            "product_name": p["product_name"],
            "current_stock": p["current_stock"],
            "lead_time_days": p["lead_time_days"],
            "safety_stock_days": 3,
        }
        for p in PRODUCTS
    ]
    return pd.DataFrame(rows)


if __name__ == "__main__":
    sales = generate_sales_history()
    inventory = generate_inventory_snapshot()

    sales.to_csv("data/sales_history.csv", index=False)
    inventory.to_csv("data/inventory_snapshot.csv", index=False)

    print(f"Generated {len(sales)} sales records for {len(PRODUCTS)} products.")
    print("Saved to data/sales_history.csv and data/inventory_snapshot.csv")
