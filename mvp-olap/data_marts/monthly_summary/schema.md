# Schema — `monthly_summary`

## Purpose

Independent data mart for monthly sales summaries. Owns its own purchases and
purchase-line data in `iceberg.monthly_summary`.

## Tables

### `iceberg.monthly_summary.purchases`

| Column | Type | Nullable | Description |
|---|---|---|---|
| `id` | `bigint` | yes | Logical purchase key. |
| `purchase_date` | `varchar` | yes | Gregorian date `YYYY-MM-DD`. |
| `purchase_time` | `varchar` | yes | Local time `HH:MM`. |
| `entered_at` | `varchar` | yes | Record timestamp. |
| `total` | `bigint` | yes | Purchase total (integer money units). |
| `cash_amount` | `bigint` | yes | Cash portion. |
| `credit_amount` | `bigint` | yes | Credit portion. |
| `currency` | `varchar` | yes | Currency label. |
| `status` | `varchar` | yes | `active` or `deleted` (soft delete). |
| `deleted_at` | `varchar` | yes | Soft-delete timestamp. |

### `iceberg.monthly_summary.purchase_items`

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
| `margin_pct` | `double` | yes | Optional margin percentage. |
| `sale_price_before` | `bigint` | yes | Sale price before update. |
| `sale_price_after` | `bigint` | yes | Sale price after update, if any. |

## Views

### `iceberg.monthly_summary.v_monthly_summary`

Grain: calendar month. Columns: `month` (`timestamp(6)` or `date`, depending on Trino output; `date` when derived from `purchase_date`), `num_purchases`,
`total_revenue`, `cash_revenue`, `credit_revenue`, `avg_line_value`.

## Business rules

- Only `status = 'active'` purchases are included.
- One row per calendar month of `purchase_date`.
- `total_revenue` sums line totals; cash/credit splits follow
  `purchase_items.payment_type`.

## Generator parameters

`MART_SCHEMA = "monthly_summary"`, same ledger parameters as the legacy
fixture: `NUM_ITEMS = 100`, `NUM_PURCHASES = 1000`, `MAX_LINES = 5`,
`DELETE_RATIO = 0.05`, `CREDIT_RATIO = 0.30`, `SEED = 42`. Tables are created
if absent and overwritten without drops.

## Verification

```bash
python3 scripts/validate_mart.py monthly_summary
PYTHON_BIN=python3 ./scripts/deploy_mart.sh monthly_summary
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.monthly_summary.v_monthly_summary ORDER BY month LIMIT 5"
```
