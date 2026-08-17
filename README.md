# Inventory Stock-Out Prediction

Predicts which products are at risk of running out of stock, classifies risk
as High/Medium/Low, and suggests when to reorder -- shown in a Streamlit
dashboard.

## Architecture

```
sales_history.csv + inventory_snapshot.csv
    -> data_loader.py    (load + validate CSVs)
    -> forecasting.py    (weighted moving average + trend -> avg daily demand,
                           days until stock-out, projected stock-out date)
    -> risk_engine.py    (reorder date = stockout_date - lead_time - safety buffer;
                           risk level from how soon that reorder date is)
    -> dashboard.py       (Streamlit UI: risk table, filters, per-product chart)
```

## How the forecast works

1. **Demand estimate** -- a weighted moving average over the last 30 days of
   sales (recent days weighted more heavily than older ones), adjusted by a
   dampened trend signal (comparing the last 14 days to the 14 days before
   that) so a single unusual week doesn't overreact the forecast.
2. **Days until stock-out** = current_stock / avg_daily_demand.
3. **Reorder date** = stockout_date - lead_time_days - safety_stock_days.
   This is the latest date you can place an order and still have new stock
   arrive before running out, with a buffer.
4. **Risk level**:
   - **High** -- reorder date is today or already in the past (you're late)
   - **Medium** -- reorder date falls within the next 7 days
   - **Low** -- reorder date is more than 7 days away

This is a simple, explainable baseline (no black-box model) that works well
with limited history. For stronger seasonality or promotional effects, swap
`forecast_daily_demand()` in `app/forecasting.py` for a Prophet or
XGBoost-based model -- the rest of the pipeline (risk classification,
reorder dates, dashboard) doesn't need to change.

## Setup

```bash
cd inventory-stockout-predictor
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Generate sample data (or use your own)

```bash
python generate_sample_data.py
```

This creates `data/sales_history.csv` and `data/inventory_snapshot.csv` with
8 synthetic products and 90 days of history, deliberately spread across
High/Medium/Low risk so the dashboard has something interesting to show.

To use your own data, replace these two CSVs with the same column schema
(see below), or use the "Upload my own CSVs" option in the dashboard sidebar.

### Expected schema

**sales_history.csv**
| column | type | description |
|---|---|---|
| date | YYYY-MM-DD | sale date |
| product_id | string | unique product identifier |
| product_name | string | display name |
| units_sold | number | units sold that day |

**inventory_snapshot.csv**
| column | type | description |
|---|---|---|
| product_id | string | unique product identifier |
| product_name | string | display name |
| current_stock | number | units currently in stock |
| lead_time_days | number | days for a reorder to arrive from supplier |
| safety_stock_days | number | extra buffer days you want to keep in reserve |

## Run

```bash
streamlit run dashboard.py
```

Opens at http://localhost:8501. Use the sidebar to switch between sample
data and your own CSV uploads, and to filter by risk level.

## Next steps / ideas for extending this

- Swap the moving-average forecast for Prophet/ARIMA/XGBoost for stronger
  seasonality handling (holiday spikes, promotions)
- Persist forecasts to a database and track prediction accuracy over time
- Add email/Slack alerts for products that cross into High risk
- Add a bulk "export reorder list" button (CSV/PDF) for High + Medium risk items

## Cold-start products

Products with no sales history yet (e.g. newly added items) can't get a
meaningful moving-average forecast. Instead of showing 0 demand (which would
hide them from risk alerts), the pipeline falls back to the company-wide
average daily demand across all known products, and flags the row with ⚠️ in
the dashboard so you know it's a rough placeholder, not a confident forecast.

## Running tests

```bash
pytest tests/ -v
```

## Sample datasets included

Two ready-to-use demo datasets ship in `data/`:
- `sales_history.csv` / `inventory_snapshot.csv` -- electronics/accessories store, 90 days
- `sales_history_grocery.csv` / `inventory_snapshot_grocery.csv` -- grocery/pharmacy store, 120 days, with weekday and mid-month seasonality

Regenerate or customize either with `generate_sample_data.py` /
`generate_sample_data_v2.py`.

## Developer
Hassan ul arefeen

GitHub: [GitHub](https://github.com/hassanarefeen)
LinkedIn: [LinkedIn](https://www.linkedin.com/in/hassan-ul-arefeen-6ab498297)

## License

MIT -- see [LICENSE](LICENSE).
