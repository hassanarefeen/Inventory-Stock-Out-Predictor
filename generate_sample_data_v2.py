"""
Alternate demo dataset: a grocery/pharmacy-style store, different products,
120 days of history, different demand patterns than the original electronics
demo. Same CSV schema, so it drops straight into the existing dashboard.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

np.random.seed(7)

PRODUCTS = [
    {"product_id": "G001", "product_name": "Basmati Rice 5kg",        "base_demand": 12, "lead_time_days": 10, "current_stock": 280},
    {"product_id": "G002", "product_name": "Cooking Oil 1L",          "base_demand": 18, "lead_time_days": 7,  "current_stock": 400},
    {"product_id": "G003", "product_name": "Paracetamol 500mg (box)", "base_demand": 25, "lead_time_days": 4,  "current_stock": 330},
    {"product_id": "G004", "product_name": "Toothpaste 100g",         "base_demand": 10, "lead_time_days": 6,  "current_stock": 150},
    {"product_id": "G005", "product_name": "Milk Powder 900g",        "base_demand": 7,  "lead_time_days": 12, "current_stock": 15},
    {"product_id": "G006", "product_name": "Hand Sanitizer 250ml",    "base_demand": 14, "lead_time_days": 5,  "current_stock": 9},
    {"product_id": "G007", "product_name": "Tea Bags (100ct)",        "base_demand": 9,  "lead_time_days": 9,  "current_stock": 220},
    {"product_id": "G008", "product_name": "Antiseptic Cream",        "base_demand": 4,  "lead_time_days": 8,  "current_stock": 65},
    {"product_id": "G009", "product_name": "Baby Diapers (pack)",     "base_demand": 16, "lead_time_days": 6,  "current_stock": 20},
    {"product_id": "G010", "product_name": "Multivitamin Tablets",    "base_demand": 6,  "lead_time_days": 11, "current_stock": 120},
]

DAYS_OF_HISTORY = 120


def generate_sales_history() -> pd.DataFrame:
    end_date = datetime(2026, 8, 17)
    start_date = end_date - timedelta(days=DAYS_OF_HISTORY)
    dates = pd.date_range(start_date, end_date, freq="D")

    rows = []
    for product in PRODUCTS:
        trend_per_day = np.random.uniform(-0.04, 0.06)
        # simple monthly seasonality bump (e.g. pharmacy items spike mid-month)
        for i, date in enumerate(dates):
            weekday_factor = 1.25 if date.weekday() in (4, 5) else 1.0
            month_bump = 1.15 if 10 <= date.day <= 15 else 1.0
            trend_factor = 1 + trend_per_day * (i / DAYS_OF_HISTORY)
            noise = np.random.poisson(max(product["base_demand"], 1))
            units = max(0, round(noise * weekday_factor * month_bump * trend_factor))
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
            "safety_stock_days": 4,
        }
        for p in PRODUCTS
    ]
    return pd.DataFrame(rows)


if __name__ == "__main__":
    sales = generate_sales_history()
    inventory = generate_inventory_snapshot()

    sales.to_csv("data/sales_history_grocery.csv", index=False)
    inventory.to_csv("data/inventory_snapshot_grocery.csv", index=False)

    print(f"Generated {len(sales)} sales records for {len(PRODUCTS)} products.")
