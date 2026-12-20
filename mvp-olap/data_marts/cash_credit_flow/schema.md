# Schema — `cash_credit_flow`

## Purpose

Independent data mart for daily cash vs credit cash-flow analysis. Owns its
purchases in `iceberg.cash_credit_flow`.

## Tables

### `iceberg.cash_credit_flow.purchases`

Grain: one row per purchase.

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

## Views

### `iceberg.cash_credit_flow.v_cash_credit_flow`

Grain: one calendar day, active purchases only. Columns:

| Column | Type | Description |
|---|---|---|
| `day` | `date` | Purchase date. |
| `cash` | `bigint` | Sum of cash amounts. |
| `credit` | `bigint` | Sum of credit amounts. |
| `total` | `bigint` | Sum of purchase totals. |
| `credit_pct` | `decimal(27,2)` | `100 * credit / total`, rounded to 2 decimals. |

## Business rules

- Only `status = 'active'` purchases are included.
- Per purchase: `total = cash_amount + credit_amount`.
- Payment type is chosen per purchase line when purchases are generated.
- Soft-deleted purchases remain in `purchases` but are excluded from the view.

## Generator parameters

`MART_SCHEMA = "cash_credit_flow"`, `NUM_PURCHASES = 1000`,
`MAX_LINES = 5`, `DELETE_RATIO = 0.05`, `CREDIT_RATIO = 0.30`, `SEED = 42`.
Tables are created if absent and overwritten without drops.

## Verification

```bash
python3 scripts/validate_mart.py cash_credit_flow
PYTHON_BIN=python3 ./scripts/deploy_mart.sh cash_credit_flow
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.cash_credit_flow.v_cash_credit_flow ORDER BY day LIMIT 5"
```
