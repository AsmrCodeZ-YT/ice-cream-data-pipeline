# Schema — `daily_sales`

## Purpose

Independent data mart for daily sales performance, revenue split between cash
and credit, and order/line metrics. Owns all data in
`iceberg.daily_sales`.

## Grain and model

- `purchases`: one row per purchase.
- `purchase_items`: one row per purchase line.
- `v_daily_sales`: one row per sale date (active purchases only).
- `v_sales_performance`: one row per sale date with derived order, line, and
  payment-share metrics.

## Tables

### `iceberg.daily_sales.purchases`

| Column | Type | Nullable | Description |
|---|---|---|---|
| `id` | `bigint` | yes | Logical purchase key. |
| `purchase_date` | `varchar` | yes | Gregorian date `YYYY-MM-DD`. |
| `purchase_time` | `varchar` | yes | Local time `HH:MM`. |
| `entered_at` | `varchar` | yes | Record timestamp `YYYY-MM-DD HH:MM:SS`. |
| `total` | `bigint` | yes | Purchase total (integer money units). |
| `cash_amount` | `bigint` | yes | Cash portion of total. |
| `credit_amount` | `bigint` | yes | Credit portion of total. |
| `currency` | `varchar` | yes | Currency label (`toman`, `usd`, `eur`). |
| `status` | `varchar` | yes | `active` or `deleted` (soft delete). |
| `deleted_at` | `varchar` | yes | Soft-delete timestamp when deleted. |

### `iceberg.daily_sales.purchase_items`

| Column | Type | Nullable | Description |
|---|---|---|---|
| `id` | `bigint` | yes | Logical purchase-line key. |
| `purchase_id` | `bigint` | yes | Logical FK to `purchases.id`. |
| `item_id` | `bigint` | yes | Synthetic item identifier. |
| `item_name` | `varchar` | yes | Item name snapshot. |
| `unit` | `varchar` | yes | Unit label. |
| `quantity` | `double` | yes | Quantity. |
| `unit_price` | `bigint` | yes | Unit price (integer money units). |
| `line_total` | `bigint` | yes | Line amount. |
| `payment_type` | `varchar` | yes | `cash` or `credit`. |
| `margin_pct` | `double` | yes | Optional sale-price margin percentage. |
| `sale_price_before` | `bigint` | yes | Sale price before update. |
| `sale_price_after` | `bigint` | yes | Sale price after update, if any. |

## Views

### `iceberg.daily_sales.v_daily_sales`

Columns: `sale_date` (`date`), `num_purchases`, `num_line_items`,
`total_revenue`, `cash_revenue`, `credit_revenue`, `avg_line_value`.

### `iceberg.daily_sales.v_sales_performance`

Columns: `sale_date`, `sale_year`, `sale_month`, `year_month`, `day_of_week`,
`day_name`, `num_purchases`, `num_line_items`, `total_revenue`,
`cash_revenue`, `credit_revenue`, `avg_line_value`, `average_order_value`,
`items_per_order`, `cash_percentage`, `credit_percentage`.

## Business rules and constraints

- Only purchases with `status = 'active'` contribute to the views.
- `total = cash_amount + credit_amount` per purchase.
- Credit vs cash is decided per purchase line (`payment_type`).
- Deleted purchases are soft-deleted; their rows remain in `purchases`.
- Dates are Gregorian ISO strings in storage; money is integer in the ledger
  tables.

## Generator parameters

`MART_SCHEMA = "daily_sales"`, `NUM_ITEMS = 100`, `NUM_PURCHASES = 1000`,
`MAX_LINES = 5`, `DELETE_RATIO = 0.05`, `CREDIT_RATIO = 0.30`, `SEED = 42`.
The generator creates tables if absent and overwrites data without dropping
tables.

## Verification

```bash
python3 scripts/validate_mart.py daily_sales
PYTHON_BIN=python3 ./scripts/deploy_mart.sh daily_sales
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.daily_sales.v_sales_performance ORDER BY sale_date LIMIT 5"
```
