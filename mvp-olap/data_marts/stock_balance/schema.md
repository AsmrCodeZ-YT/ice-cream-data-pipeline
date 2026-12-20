# Schema — `stock_balance`

## Purpose

Independent data mart for stock balance derived from stock movements. Owns its
own movement ledger in `iceberg.stock_balance`.

## Tables

### `iceberg.stock_balance.stock_movements`

Grain: one row per stock movement. `purchase` rows are positive; `reversal`
rows are negative.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `id` | `bigint` | yes | Logical movement key. |
| `item_id` | `bigint` | yes | Item identifier. |
| `type` | `varchar` | yes | `purchase` or `reversal`. |
| `quantity` | `double` | yes | Signed quantity (positive purchase, negative reversal). |
| `reference_id` | `bigint` | yes | Logical reference to the purchase. |
| `created_at` | `varchar` | yes | Movement timestamp `YYYY-MM-DD HH:MM:SS`. |

## Views

### `iceberg.stock_balance.v_stock_balance`

Grain: `item_id`. Columns:

| Column | Type | Description |
|---|---|---|
| `item_id` | `bigint` | Item identifier. |
| `total_purchased` | `double` | Sum of positive purchase quantities. |
| `total_reversed` | `double` | Sum of reversed quantities as positive numbers. |
| `net_movement` | `double` | Signed sum of all movements. |
| `num_movements` | `bigint` | Movement row count. |

## Business rules

- Stock balance comes from the movement ledger, not from mutable stock fields.
- A purchase movement adds stock; a reversal movement subtracts the same signed
  quantity (stored negative).
- `net_movement = total_purchased - total_reversed`.

## Generator parameters

`MART_SCHEMA = "stock_balance"`, `N_ITEMS = 100`, `N_PURCHASES = 1000`,
`MAX_LINES = 3`, `REVERSAL_RATIO = 0.05`, `SEED = 42`. Tables are created if
absent and overwritten without drops.

## Verification

```bash
python3 scripts/validate_mart.py stock_balance
PYTHON_BIN=python3 ./scripts/deploy_mart.sh stock_balance
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.stock_balance.v_stock_balance ORDER BY item_id LIMIT 5"
```
