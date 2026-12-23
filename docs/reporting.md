# Dashboard and reporting

All reporting endpoints require a bearer token. Responses use decimal strings for monetary amounts. Examples below illustrate the response shape.

## Dashboard

`GET /api/dashboard?category_id=1&start=2026-01-01T00:00:00&end=2026-01-31T23:59:59`

The response contains `total_products`, `active_products`, `total_units`, `inventory_cost`, `low_stock_products`, `purchases`, `sales`, `total_purchases`, `total_sales`, `recent_transactions` and `low_stock_items`. Purchase and sales totals are monetary amounts. The plural `purchases` and `sales` fields are transaction counts.

Product counts, stock and valuation describe the current active inventory. Dates apply to transaction counts, amounts and recent movements. Category filtering applies to both. Each preview contains at most five rows.

`GET /api/reports/activity` returns daily purchase and sales amounts for the Chart.js chart. It accepts the same filters, defaults to the last 30 days and limits the range to 366 days. Days without movements are omitted.

## Reports

| Endpoint | Result |
| --- | --- |
| `GET /api/reports/inventory` | Current active products and values |
| `GET /api/reports/low-stock` | Active products at or below reorder level |
| `GET /api/reports/purchases` | Purchase history |
| `GET /api/reports/sales` | Sales history |
| `GET /api/reports/valuation` | Per-product cost and retail values plus overall totals |
| `GET /api/reports/transactions` | Combined transaction counts and amounts |

The five detailed reports return `items`, `total`, `page` and `size`. Valuation also returns `total_cost` and `total_retail` across all matching products. For example, a valuation row can look like

```json
{
  "product_id": 1,
  "sku": "P-001",
  "product_name": "Pen",
  "category_id": 1,
  "category_name": "Office",
  "current_stock": 4,
  "reorder_level": 2,
  "cost_price": "1.25",
  "selling_price": "2.50",
  "cost_value": "5.00",
  "retail_value": "10.00"
}
```

Category filters apply to every report. Date filters apply to purchase and sales history. Snapshot reports reject date filters because the system stores current stock rather than historical daily snapshots. Dates are inclusive and interpreted as UTC when no offset is provided. History uses the product's current category.

Export any detailed report with `GET /api/reports/{name}/export`, for example `/api/reports/sales/export?category_id=1`. CSV includes all matching rows regardless of pagination. The server streams rows and neutralizes spreadsheet formula prefixes in text fields.

## SQL approach

The SQLAlchemy queries live in `backend/app/services/report_service.py`.

- Dashboard inventory uses `COUNT`, `SUM`, `COALESCE` and `CASE` in one aggregate query. The conditional sum counts low-stock rows.
- Transaction totals use `GROUP BY transaction_type` with `COUNT` and `SUM(total_amount)`. The database returns at most two grouped rows.
- The activity chart groups by `DATE(created_at)` and uses conditional sums for the two series.
- Report rows join products and categories to include readable names without a query per row.
- Valuation multiplies current stock by cost or selling price. Aggregate totals are calculated in SQL across the filtered set.
- Detailed reports count matching rows and apply SQL offset and limit. The export streams the full filtered query.

Migration `0002_report_indexes` adds indexes on transaction date and on transaction type plus date. Apply it with `python -m alembic upgrade head` after configuring MySQL.

## Frontend

`frontend/static/js/pages/dashboard.js` fetches the summary and daily activity, then updates cards, tables and a Chart.js line chart. `pages/reports.js` fetches the selected report, handles pagination and downloads CSV through the authenticated API helper. Filter values are sent using `URLSearchParams`.
