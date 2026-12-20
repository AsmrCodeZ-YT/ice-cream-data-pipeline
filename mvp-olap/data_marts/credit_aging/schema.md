# Schema — `credit_aging`

## Purpose

Independent data mart for outstanding customer credit and aging buckets. Owns
its purchases and credit settlements in `iceberg.credit_aging`.

## Tables

### `iceberg.credit_aging.purchases`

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

### `iceberg.credit_aging.credit_settlements`

| Column | Type | Nullable | Description |
|---|---|---|---|
| `id` | `bigint` | yes | Logical settlement key. |
| `purchase_id` | `bigint` | yes | Logical FK to `purchases.id`. |
| `purchase_item_id` | `bigint` | yes | Optional logical FK to a purchase line. |
| `amount` | `bigint` | yes | Settled amount (integer money units). |
| `settled_at` | `varchar` | yes | Settlement timestamp. |

## Views

### `iceberg.credit_aging.v_credit_aging`

Grain: one active credit purchase. Columns: `purchase_id`, `purchase_date`,
`credit_amount`, `settled_amount`, `outstanding`, `aging_days`
(`integer`), `aging_bucket` (`0-30`, `31-60`, `61-90`, `90+`).

## Business rules

- `outstanding = credit_amount - sum(credit_settlements.amount)` per purchase.
- Only active purchases with `credit_amount > 0` appear.
- `aging_days` is calculated from `purchase_date` to Trino `CURRENT_DATE`.
- Aging buckets are `0-30`, `31-60`, `61-90`, `90+` days.
- Soft-deleted purchases remain in storage but are excluded from the view.

## Generator parameters

`MART_SCHEMA = "credit_aging"`, `NUM_ITEMS = 100`, `NUM_PURCHASES = 1000`,
`MAX_LINES = 5`, `DELETE_RATIO = 0.05`, `CREDIT_RATIO = 0.30`,
`SETTLE_RATIO = 0.60`, `SEED = 42`. Settlements are generated against a
fixed `as_of` date of 2025-01-01 for deterministic output. Tables are created
if absent and overwritten without drops.

## Verification

```bash
python3 scripts/validate_mart.py credit_aging
PYTHON_BIN=python3 ./scripts/deploy_mart.sh credit_aging
docker exec -i trino trino --execute \
  "SELECT aging_bucket, COUNT(*) AS num_purchases, SUM(outstanding) AS outstanding FROM iceberg.credit_aging.v_credit_aging GROUP BY aging_bucket ORDER BY aging_bucket"
```
