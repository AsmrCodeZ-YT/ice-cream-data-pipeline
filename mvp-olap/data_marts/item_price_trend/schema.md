# Schema — `item_price_trend`

## Purpose

Independent data mart for item purchase price history and monthly price
trends. Owns its price history in `iceberg.item_price_trend`.

## Tables

### `iceberg.item_price_trend.price_history`

Grain: one row per recorded purchase price event (3,000 synthetic records).

| Column | Type | Nullable | Description |
|---|---|---|---|
| `id` | `bigint` | yes | Logical price-history key. |
| `item_id` | `bigint` | yes | Item identifier. |
| `purchase_item_id` | `bigint` | yes | Logical reference to a purchase line. |
| `price` | `bigint` | yes | Recorded purchase price (integer money units). |
| `avg_cost_after` | `double` | yes | Average cost after this price. |
| `recorded_at` | `varchar` | yes | Timestamp `YYYY-MM-DD HH:MM:SS`. |

## Views

### `iceberg.item_price_trend.v_item_price_trend`

Grain: `item_id` + calendar month. Columns: `item_id`, `month`
(`timestamp(6)`), `avg_price` (`double`), `min_price` (`bigint`),
`max_price` (`bigint`), `num_purchases` (`bigint`).

## Business rules

- Each price-history record belongs to one item and one timestamp.
- Monthly aggregates group by `item_id` and the month of `recorded_at`.
- Prices are stored as integer money units; `avg_cost_after` is a REAL/double
  audit value per the existing domain contract.

## Generator parameters

`MART_SCHEMA = "item_price_trend"`, `N_ITEMS = 100`,
`N_PRICE_RECORDS = 3000`, `SEED = 42`. Tables are created if absent and
overwritten without drops.

## Verification

```bash
python3 scripts/validate_mart.py item_price_trend
PYTHON_BIN=python3 ./scripts/deploy_mart.sh item_price_trend
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.item_price_trend.v_item_price_trend ORDER BY month, item_id LIMIT 5"
```
