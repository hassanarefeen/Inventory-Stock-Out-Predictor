import pandas as pd

from app.risk_engine import add_risk_and_reorder


def make_forecast_row(product_id, stockout_days_from_today, lead_time_days, safety_stock_days, today):
    stockout_date = today + pd.Timedelta(days=stockout_days_from_today) if stockout_days_from_today is not None else None
    return {
        "product_id": product_id,
        "product_name": f"Product {product_id}",
        "current_stock": 50,
        "avg_daily_demand": 5,
        "days_until_stockout": stockout_days_from_today,
        "stockout_date": stockout_date,
        "lead_time_days": lead_time_days,
        "safety_stock_days": safety_stock_days,
        "is_cold_start": False,
    }


def test_high_risk_when_reorder_date_already_passed():
    today = pd.Timestamp("2026-08-17")
    # stockout in 3 days, but lead time + safety = 10 days -> reorder date is 7 days ago
    df = pd.DataFrame([make_forecast_row("P1", 3, lead_time_days=8, safety_stock_days=2, today=today)])
    result = add_risk_and_reorder(df, today=today)
    assert result.iloc[0]["risk_level"] == "High"


def test_medium_risk_when_reorder_within_a_week():
    today = pd.Timestamp("2026-08-17")
    # stockout in 20 days, lead+safety=10 -> reorder date in 10 days -> within the 7-day medium window? no, 10 > 7
    # adjust so reorder falls within 7 days: stockout in 12 days, lead+safety=10 -> reorder in 2 days
    df = pd.DataFrame([make_forecast_row("P1", 12, lead_time_days=8, safety_stock_days=2, today=today)])
    result = add_risk_and_reorder(df, today=today)
    assert result.iloc[0]["risk_level"] == "Medium"


def test_low_risk_when_reorder_date_far_away():
    today = pd.Timestamp("2026-08-17")
    # stockout in 60 days, lead+safety=10 -> reorder date in 50 days -> well beyond the 7-day window
    df = pd.DataFrame([make_forecast_row("P1", 60, lead_time_days=8, safety_stock_days=2, today=today)])
    result = add_risk_and_reorder(df, today=today)
    assert result.iloc[0]["risk_level"] == "Low"


def test_no_stockout_date_defaults_to_low_risk():
    today = pd.Timestamp("2026-08-17")
    df = pd.DataFrame([make_forecast_row("P1", None, lead_time_days=8, safety_stock_days=2, today=today)])
    result = add_risk_and_reorder(df, today=today)
    assert result.iloc[0]["risk_level"] == "Low"


def test_results_sorted_high_risk_first():
    today = pd.Timestamp("2026-08-17")
    df = pd.DataFrame([
        make_forecast_row("LOW", 60, lead_time_days=8, safety_stock_days=2, today=today),
        make_forecast_row("HIGH", 3, lead_time_days=8, safety_stock_days=2, today=today),
        make_forecast_row("MED", 12, lead_time_days=8, safety_stock_days=2, today=today),
    ])
    result = add_risk_and_reorder(df, today=today)
    assert list(result["product_id"]) == ["HIGH", "MED", "LOW"]
