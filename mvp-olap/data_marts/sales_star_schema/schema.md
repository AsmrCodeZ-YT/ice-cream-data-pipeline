# Schema — `sales_star_schema`

## Purpose

Independent star-schema sales data mart. Generates its own synthetic sales
data and owns every physical table in `iceberg.sales_star_schema`.

## Grain and model

- Star schema: five dimensions and one sales-line fact table.
- Grain of `fact_sales`: one row per sale line (`order_id`, `order_line`).
- Logical keys and relationships are documented below; Iceberg does not
  enforce primary or foreign key constraints.

## Tables

### `iceberg.sales_star_schema.dim_date`

Grain: one row per calendar day, 2023-01-01 through 2024-12-31.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `date_key` | `integer` | no | Surrogate date key (`YYYYMMDD`). |
| `full_date` | `date` | no | Gregorian calendar date. |
| `year` | `integer` | no | Calendar year. |
| `quarter` | `integer` | no | Quarter 1-4. |
| `month` | `integer` | no | Month 1-12. |
| `day` | `integer` | no | Day of month. |
| `weekday_name` | `varchar` | no | Weekday name. |
| `is_weekend` | `boolean` | no | True for Saturday/Sunday. |

### `iceberg.sales_star_schema.dim_product`

Grain: one row per product.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `product_key` | `bigint` | no | Surrogate product key. |
| `product_id` | `varchar` | no | Business product identifier. |
| `product_name` | `varchar` | no | Product name. |
| `category` | `varchar` | no | Product category. |
| `subcategory` | `varchar` | no | Product subcategory. |
| `size` | `varchar` | yes | Product size, when applicable. |
| `unit_cost` | `decimal(10,2)` | no | Unit cost. |
| `list_price` | `decimal(10,2)` | no | List price. |
| `is_active` | `boolean` | no | Active product flag. |

### `iceberg.sales_star_schema.dim_customer`

Grain: one row per customer (2,000 customers).

| Column | Type | Nullable | Description |
|---|---|---|---|
| `customer_key` | `bigint` | no | Surrogate customer key. |
| `customer_id` | `varchar` | no | Business customer identifier. |
| `full_name` | `varchar` | no | Synthetic customer name. |
| `gender` | `varchar` | no | Synthetic gender category. |
| `age_group` | `varchar` | no | Age bucket. |
| `city` | `varchar` | no | City. |
| `loyalty_tier` | `varchar` | no | Loyalty tier. |
| `join_date` | `date` | no | Join date. |

### `iceberg.sales_star_schema.dim_employee`

Grain: one row per employee (25 employees).

| Column | Type | Nullable | Description |
|---|---|---|---|
| `employee_key` | `bigint` | no | Surrogate employee key. |
| `employee_id` | `varchar` | no | Business employee identifier. |
| `full_name` | `varchar` | no | Synthetic employee name. |
| `role` | `varchar` | no | Job role. |
| `hire_date` | `date` | no | Hire date. |

### `iceberg.sales_star_schema.dim_payment_method`

Grain: one row per payment method.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `payment_key` | `bigint` | no | Surrogate payment-method key. |
| `method_name` | `varchar` | no | Payment method name. |

### `iceberg.sales_star_schema.fact_sales`

Grain: one row per sale line (50,000 fact lines).

| Column | Type | Nullable | Description |
|---|---|---|---|
| `sale_line_key` | `bigint` | no | Surrogate sale-line key (logical PK). |
| `order_id` | `varchar` | no | Order identifier. |
| `order_line` | `integer` | no | Line number within the order. |
| `date_key` | `integer` | no | Logical FK to `dim_date.date_key`. |
| `product_key` | `bigint` | no | Logical FK to `dim_product.product_key`. |
| `customer_key` | `bigint` | yes | Logical FK to `dim_customer.customer_key`; nullable for anonymous sales. |
| `employee_key` | `bigint` | no | Logical FK to `dim_employee.employee_key`. |
| `payment_key` | `bigint` | no | Logical FK to `dim_payment_method.payment_key`. |
| `quantity` | `integer` | no | Units sold. |
| `unit_price` | `decimal(10,2)` | no | Unit selling price. |
| `discount_amount` | `decimal(10,2)` | no | Discount amount. |
| `gross_amount` | `decimal(10,2)` | no | Quantity × unit price. |
| `net_amount` | `decimal(10,2)` | no | Gross amount minus discount. |
| `cost_amount` | `decimal(10,2)` | no | Quantity × unit cost. |
| `profit_amount` | `decimal(10,2)` | no | Net amount minus cost. |
| `created_at` | `timestamp(6)` | no | Sale timestamp. |

## Views

All views are defined in `mart.sql` and reference only
`iceberg.sales_star_schema.*`.

### `iceberg.sales_star_schema.v_purchase_ledger`

Denormalized purchase-line view joining `fact_sales` to all dimensions.
Columns: `order_id`, `order_line`, `full_date`, `product_name`, `category`,
`quantity`, `unit_price`, `gross_amount`, `discount_amount`, `net_amount`,
`profit_amount`, `customer_name`, `loyalty_tier`, `employee_name`,
`payment_method`, `created_at`.

### `iceberg.sales_star_schema.v_daily_sales`

Grain: `full_date`. Columns: `full_date`, `orders` (distinct order count),
`units` (sum quantity), `revenue` (sum net amount), `profit` (sum profit).

### `iceberg.sales_star_schema.v_product_performance`

Grain: `product_name` + `category`. Columns: `product_name`, `category`,
`units_sold`, `revenue`, `profit`.

## Business rules

- `gross_amount = quantity * unit_price`.
- `net_amount = gross_amount - discount_amount`.
- `profit_amount = net_amount - cost_amount`.
- Discounts are applied only to a subset of lines; `discount_amount` is zero
  otherwise.
- All dates are Gregorian ISO dates; all money uses decimal amounts in this
  mart (unlike the legacy ledger integer-money model).

## Generator parameters

Constants at the top of `generator.py`:

- `MART_SCHEMA = "sales_star_schema"`
- `START_DATE = 2023-01-01`, `END_DATE = 2024-12-31`
- `N_CUSTOMERS = 2000`, `N_EMPLOYEES = 25`, `N_FACT_LINES = 50000`
- `SEED = 42`

The generator creates the namespace/tables if absent and uses Iceberg
overwrite semantics; it never drops or purges tables.

## Verification

```bash
python3 scripts/validate_mart.py sales_star_schema
PYTHON_BIN=python3 ./scripts/deploy_mart.sh sales_star_schema
docker exec -i trino trino --execute \
  "SHOW TABLES IN iceberg.sales_star_schema"
```
