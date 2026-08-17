"""
Forecasting core: estimates daily demand per product from recent sales
history, and projects when each product will run out of stock.

Method: weighted moving average (recent days matter more than older days)
plus a simple linear trend adjustment. This is intentionally simple and
explainable -- swap in Prophet/ARIMA/XGBoost in forecast_daily_demand() if
you need to model strong seasonality or promotions.
"""

import numpy as np
import pandas as pd

RECENT_WINDOW_DAYS = 30
TREND_WINDOW_DAYS = 14


def forecast_daily_demand(sales_df: pd.DataFrame, product_id: str) -> tuple[float, bool]:
    """Returns (estimated average units-sold-per-day, is_cold_start).

    is_cold_start is True when there's no sales history at all for this
    product -- the caller should treat the forecast as a rough placeholder
    rather than a confident prediction (e.g. flag it in the UI, or fall back
    to a category/company-wide average demand instead of 0).
    """
    product_sales = sales_df[sales_df["product_id"] == product_id].sort_values("date")

    if product_sales.empty:
        return 0.0, True

    recent = product_sales.tail(RECENT_WINDOW_DAYS)
    if recent.empty:
        return 0.0, True

    # Weighted moving average: linearly increasing weights so the most
    # recent days count more than days from a month ago
    weights = np.linspace(1, 2, len(recent))
    weighted_avg = np.average(recent["units_sold"], weights=weights)

    # Trend adjustment: compare last TREND_WINDOW_DAYS avg vs the window before it
    trend_recent = product_sales.tail(TREND_WINDOW_DAYS)["units_sold"].mean()
    trend_prior = product_sales.tail(TREND_WINDOW_DAYS * 2).head(TREND_WINDOW_DAYS)["units_sold"].mean()

    if pd.notna(trend_recent) and pd.notna(trend_prior) and trend_prior > 0:
        trend_ratio = trend_recent / trend_prior
        # Dampen the trend effect so a single noisy week doesn't overreact the forecast
        trend_ratio = 1 + (trend_ratio - 1) * 0.5
        trend_ratio = np.clip(trend_ratio, 0.5, 1.5)
        weighted_avg *= trend_ratio

    return max(weighted_avg, 0.0), False


def days_until_stockout(current_stock: float, daily_demand: float) -> float:
    if daily_demand <= 0:
        return float("inf")
    return current_stock / daily_demand


def build_forecast_table(sales_df: pd.DataFrame, inventory_df: pd.DataFrame, as_of_date=None) -> pd.DataFrame:
    if as_of_date is None:
        as_of_date = sales_df["date"].max()

    # Fallback demand for cold-start products (no sales history at all):
    # use the company-wide average daily demand across all known products
    # rather than assuming 0, which would hide the product from risk alerts.
    known_demands = []
    for pid in inventory_df["product_id"]:
        d, cold = forecast_daily_demand(sales_df, pid)
        if not cold:
            known_demands.append(d)
    fallback_demand = float(np.mean(known_demands)) if known_demands else 1.0

    rows = []
    for _, inv_row in inventory_df.iterrows():
        product_id = inv_row["product_id"]
        daily_demand, is_cold_start = forecast_daily_demand(sales_df, product_id)

        if is_cold_start:
            daily_demand = fallback_demand

        days_left = days_until_stockout(inv_row["current_stock"], daily_demand)

        stockout_date = (
            as_of_date + pd.Timedelta(days=days_left) if np.isfinite(days_left) else None
        )

        rows.append({
            "product_id": product_id,
            "product_name": inv_row["product_name"],
            "current_stock": inv_row["current_stock"],
            "avg_daily_demand": round(daily_demand, 2),
            "days_until_stockout": round(days_left, 1) if np.isfinite(days_left) else None,
            "stockout_date": stockout_date,
            "lead_time_days": inv_row["lead_time_days"],
            "safety_stock_days": inv_row["safety_stock_days"],
            "is_cold_start": is_cold_start,
        })

    return pd.DataFrame(rows)
