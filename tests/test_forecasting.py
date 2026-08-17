import pandas as pd
import pytest

from app.forecasting import forecast_daily_demand, days_until_stockout, build_forecast_table


def make_sales_df(product_id, daily_units, num_days=30, start="2026-07-01"):
    dates = pd.date_range(start, periods=num_days, freq="D")
    return pd.DataFrame({
        "date": dates,
        "product_id": [product_id] * num_days,
        "product_name": ["Test Product"] * num_days,
        "units_sold": daily_units if isinstance(daily_units, list) else [daily_units] * num_days,
    })


def test_forecast_daily_demand_constant_sales():
    sales = make_sales_df("P1", 10, num_days=30)
    demand, is_cold_start = forecast_daily_demand(sales, "P1")
    assert not is_cold_start
    assert demand == pytest.approx(10, abs=0.5)


def test_forecast_daily_demand_no_history_is_cold_start():
    sales = make_sales_df("P1", 10, num_days=30)
    demand, is_cold_start = forecast_daily_demand(sales, "P_UNKNOWN")
    assert is_cold_start is True
    assert demand == 0.0


def test_forecast_daily_demand_upward_trend_weighted_higher():
    # first half low sales, second half high sales -> recent-weighted average
    # should sit above the simple flat average
    units = [5] * 15 + [15] * 15
    sales = make_sales_df("P1", units, num_days=30)
    demand, _ = forecast_daily_demand(sales, "P1")
    simple_avg = sum(units) / len(units)
    assert demand > simple_avg


def test_days_until_stockout_normal_case():
    assert days_until_stockout(current_stock=100, daily_demand=10) == 10


def test_days_until_stockout_zero_demand_is_infinite():
    assert days_until_stockout(current_stock=100, daily_demand=0) == float("inf")


def test_build_forecast_table_cold_start_uses_fallback_demand():
    sales = make_sales_df("P1", 10, num_days=30)
    inventory = pd.DataFrame([
        {"product_id": "P1", "product_name": "Known", "current_stock": 100, "lead_time_days": 5, "safety_stock_days": 2},
        {"product_id": "P2", "product_name": "New Product", "current_stock": 50, "lead_time_days": 5, "safety_stock_days": 2},
    ])
    result = build_forecast_table(sales, inventory)

    p2_row = result[result["product_id"] == "P2"].iloc[0]
    assert bool(p2_row["is_cold_start"]) is True
    # fallback should use the known product's average, not zero
    assert p2_row["avg_daily_demand"] > 0
