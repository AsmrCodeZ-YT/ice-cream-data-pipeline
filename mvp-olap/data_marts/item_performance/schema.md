# Schema — `item_performance`

## Purpose

Independent data mart for item-level purchasing performance and item catalog
attributes. Owns its own items, purchases, and purchase-line data in
`iceberg.item_performance`.

## Tables

### `iceberg.item_performance.items`

Grain: one row per item (100 items).

| Column | Type | Nullable | Description |
|---|---|---|---|
| `id` | `bigint` | yes | Logical item key. |
| `name` | `varchar` | yes | Item name. |
| `unit` | `varchar` | yes | Unit label. |
| `current_stock` | `double` | yes | Current stock. |
| `avg_cost` | `double` | yes | Average unit cost. |
| `last_price` | `bigint` | yes | Last purchase price (integer money). |
| `sale_price` | `bigint` | yes | Sale price (integer money). |
| `is_active` | `integer` | yes | 1 active, 0 inactive. |
| `created_at` | `varchar` | yes | Record timestamp. |

### `iceberg.item_performance.purchases`

Columns: `id` (`bigint`), `purchase_date` (`varchar`), `purchase_time`
(`varchar`), `entered_at` (`varchar`), `total` (`bigint`), `cash_amount`
(`bigint`), `credit_amount` (`bigint`), `currency` (`varchar`), `status`
(`varchar`), `deleted_at` (`varchar`, nullable).

### `iceberg.item_performance.purchase_items`

Columns: `id` (`bigint`), `purchase_id` (`bigint`), `item_id` (`bigint`),
`item_name` (`varchar`), `unit` (`varchar`), `quantity` (`double`),
`unit_price` (`bigint`), `line_total` (`bigint`), `payment_type` (`varchar`),
`margin_pct` (`double`, nullable), `sale_price_before` (`bigint`),
`sale_price_after` (`bigint`, nullable).

## Views

### `iceberg.item_performance.v_dim_items`

Grain: one row per item. Columns: `item_id`, `name`, `unit`, `current_stock`,
`avg_cost`, `last_price`, `sale_price`, `is_active`, `created_at`.

### `iceberg.item_performance.v_item_performance`

Grain: `item_id`, active purchases only. Columns: `item_id`, `item_name`,
`unit`, `num_purchases`, `total_qty`, `total_cost` (sum line totals),
`avg_unit_price`, `min_unit_price`, `max_unit_price`, `last_purchase_date`.

## Business rules

- `purchases.status = 'active'` filters out soft-deleted purchases.
- Performance metrics aggregate `purchase_items` joined to active purchases.
- `is_active` uses 0/1 integer convention from the ledger domain.

## Generator parameters

`MART_SCHEMA = "item_performance"`, `NUM_ITEMS = 100`,
`NUM_PURCHASES = 1000`, `MAX_LINES = 5`, `DELETE_RATIO = 0.05`,
`CREDIT_RATIO = 0.30`, `SEED = 42`. Tables are created if absent and
overwritten without drops.

## Verification

```bash
python3 scripts/validate_mart.py item_performance
PYTHON_BIN=python3 ./scripts/deploy_mart.sh item_performance
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.item_performance.v_item_performance ORDER BY total_cost DESC LIMIT 5"
```
