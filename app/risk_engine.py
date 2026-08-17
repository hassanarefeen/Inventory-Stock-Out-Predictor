"""
Classifies each product's stock-out risk (High/Medium/Low) and computes a
suggested reorder date, based on days-until-stockout relative to the
product's supplier lead time and safety buffer.

Logic:
- reorder_date = stockout_date - lead_time_days - safety_stock_days
  (i.e. order early enough that new stock arrives before you'd run out,
  with a safety buffer)
- High risk: reorder_date is today or in the past (you're already late)
- Medium risk: reorder_date falls within the next 7 days
- Low risk: reorder_date is more than 7 days away
"""

import pandas as pd

MEDIUM_RISK_WINDOW_DAYS = 7


def classify_risk(row: pd.Series, today: pd.Timestamp) -> str:
    if row["reorder_date"] is None or pd.isna(row["reorder_date"]):
        return "Low"

    days_until_reorder = (row["reorder_date"] - today).days

    if days_until_reorder <= 0:
        return "High"
    elif days_until_reorder <= MEDIUM_RISK_WINDOW_DAYS:
        return "Medium"
    else:
        return "Low"


def add_risk_and_reorder(forecast_df: pd.DataFrame, today=None) -> pd.DataFrame:
    df = forecast_df.copy()

    if today is None:
        today = pd.Timestamp.now().normalize()

    df["reorder_date"] = df.apply(
        lambda r: (
            r["stockout_date"] - pd.Timedelta(days=r["lead_time_days"] + r["safety_stock_days"])
            if pd.notna(r["stockout_date"]) else None
        ),
        axis=1,
    )

    df["risk_level"] = df.apply(lambda r: classify_risk(r, today), axis=1)

    risk_order = {"High": 0, "Medium": 1, "Low": 2}
    df["_risk_sort"] = df["risk_level"].map(risk_order)
    df = df.sort_values(["_risk_sort", "days_until_stockout"], na_position="last").drop(columns="_risk_sort")

    return df.reset_index(drop=True)
