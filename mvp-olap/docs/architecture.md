# Architecture - Coffee Shop OLAP MVP

Reference of what exists where, how data moves, and which gaps are known.
Status line: documented 2026-12-20 from repo files; Docker was not running, so
runtime behavior was not verified live.

## 1. Services (docker-compose.yml)

All services are on the `iceberg_net` bridge network.

| Service | Container | Image | Ports (host:container) | Purpose |
|---|---|---|---|---|
| `spark-iceberg` | `spark-iceberg` | `tabulario/spark-iceberg` | 8888 Jupyter, 8081:8080 Spark UI, 10000, 10001 | Notebooks + PySpark/PyIceberg jobs |
| `rest` | `iceberg-rest` | `apache/iceberg-rest-fixture` | 8181:8181 | Iceberg REST catalog, warehouse `s3://warehouse/` |
| `object-store` | `object-store` | `rustfs/rustfs:1.0.0` | 9000:9000 S3, 9001:9001 console | S3-compatible storage |
| `create-bucket` | `create-bucket` | `rustfs/rustfs:1.0.0` | - | One-shot: creates `warehouse` bucket |
| `trino` | `trino` | `trinodb/trino:latest` | 8080:8080 | SQL query engine |
| `db` | `superset_db` | `postgres:17` | internal | Superset metadata DB |
| `redis` | `superset_cache` | `redis:7` | internal | Superset cache |
| `superset` | `superset_app` | Apache Superset | 8088:8088 | BI app |
| `superset-init` | `superset_init` | Apache Superset | - | One-shot DB migration + admin init |
| `superset-worker`, `superset-worker-beat` | ... | Apache Superset | - | Celery workers |

Notes:

- Port 8080 was intentionally given to Trino; Spark UI moved to 8081.
- Dev credentials `admin` / `password` are hardcoded for Spark, REST, RustFS
  and Trino catalog. Local dev only.
- Volumes: `superset_home`, `db_home`, `redis` are named volumes; `./warehouse`
  is bind-mounted into Spark at `/home/iceberg/warehouse`; `./notebooks` into
  `/home/iceberg/notebooks/notebooks`; `./db/coffee_shop.duckdb` into
  `/app/data/coffee_shop.duckdb` for Superset; `./trino/catalog` read-only into
  Trino.
- Superset env comes from `docker/.env` (required) and `docker/.env-local`
  (optional). `COMPOSE_PROJECT_NAME=superset` in `docker/.env`.

## 2. Storage and catalogs

Two catalogs matter, and they are the main source of drift:

### A) Trino side: `iceberg` catalog

`trino/catalog/iceberg.properties`:

```properties
connector.name=iceberg
iceberg.catalog.type=rest
iceberg.rest-catalog.uri=http://rest:8181
iceberg.rest-catalog.warehouse=s3://warehouse/
s3.endpoint=http://object-store:9000
s3.path-style-access=true
```

Trino sees whatever is registered in the REST catalog (`rest` container) backed
by RustFS. `rest` itself stores metadata where its fixture configures it, and
data files go to `s3://warehouse/`.

Catalog name in Trino SQL: `iceberg`. Example:
`SELECT * FROM iceberg.mart.daily_sales`.

### B) Spark side: `demo` catalog (notebook)

`notebooks/datamart.ipynb` calls `spark.catalog.setCurrentCatalog("demo")`
and writes `demo.shop.*` / `demo.mart.*`. The notebook also mounts
`./warehouse` (local disk) and the image normally defaults `demo` to a Hadoop
catalog on `/home/iceberg/warehouse`.

Consequence to verify: tables created by the notebook may be local to Spark and
invisible to Trino. `gen_BookOfSales.py` does it correctly for sharing: it uses
`load_catalog("rest", uri="http://localhost:8181", warehouse="s3://warehouse/")`
so its `iceberg.shop_mart` tables live in the REST catalog Trino reads.

Rule: any table Trino/Superset must see has to be written through the REST
catalog (`localhost:8181` from host, `rest:8181` inside Docker).

## 3. Data layers and naming

Intended layering:

```text
raw ledger       shop.*            (demo.shop in notebook)
marts            mart.*            (demo.mart in notebook)
reporting views  reporting.vw_*    (Trino, source files views/vw_*.sql)
```

Actual namespaces currently referenced in the repo:

| Namespace | Created by | Consumed by | Status |
|---|---|---|---|
| `demo.shop` (9 tables) | `notebooks/datamart.ipynb` | `demo.mart` transforms in notebook | Ledger model, Spark-only likely |
| `demo.mart` (8 tables) | `notebooks/datamart.ipynb` | nothing else in repo | Marts of ledger model |
| `iceberg.shop_mart` (6 tables) | `gen_BookOfSales.py` | `gen-bookofsales.sql` views | Star-schema model, REST catalog |
| `iceberg.shop_mart.v_*` (3 views) | `gen-bookofsales.sql` | no consumer in repo | Needs manual apply (no script) |
| `iceberg.mart` | NOTHING in repo | `views/vw_sales_performance.sql` | Missing / broken dependency |
| `iceberg.reporting.vw_sales_performance` | `deploy_views.sh` + `views/` | Superset (assumed) | SQL points at missing `iceberg.mart.daily_sales` |

Do not add a fifth naming scheme. If a new layer is needed, propose it and
record the decision in `docs/decisions.md`.

## 4. Ledger model (`shop.*`, spec in `sheama/BookSalesPannel.md`)

Defined in notebook cell "Code" (Spark StructTypes) and the Persian spec.

| Table | Key columns (purpose) |
|---|---|
| `settings` | `calendar` (`jalali`/`gregorian`), `currency` (`toman`/`usd`/`eur`), `language` (`fa`/`en`) |
| `items` | `id`, `name` UNIQUE, `unit`, `current_stock` REAL, `avg_cost` REAL, `last_price` INT, `sale_price` INT, `is_active` INT, `created_at` |
| `purchases` | `id`, `purchase_date`, `purchase_time`, `entered_at`, `total`, `cash_amount`, `credit_amount`, `currency`, `status` (`active`/`deleted`), `deleted_at` |
| `purchase_items` | `id`, `purchase_id`, `item_id`, `item_name`, `unit`, `quantity` REAL, `unit_price` INT, `line_total` INT, `payment_type` (`cash`/`credit`), `margin_pct` REAL, `sale_price_before` INT, `sale_price_after` INT |
| `price_history` | `id`, `item_id`, `purchase_item_id`, `price` INT, `avg_cost_after` REAL, `recorded_at` |
| `stock_movements` | `id`, `item_id`, `type` (`purchase`/`reversal`), `quantity` REAL (signed), `reference_id`, `created_at` |
| `credit_settlements` | `id`, `purchase_id`, `purchase_item_id` (nullable), `amount` INT, `settled_at` |
| `event_log` | `id`, `event_type` (`add`/`delete`/`edit`/`save`/`settle`), `entity` (`row`/`item`/`purchase`/`settings`), `entity_id`, `description`, `payload` JSON text, `created_at` |
| `drafts` | `id`, `data` JSON text, `updated_at` |

Business rules: outstanding credit = `purchases.credit_amount` minus sum of
`credit_settlements.amount` for that purchase. Stock balance comes from
`stock_movements` (`purchase` positive, `reversal` negative). Every delete is
soft and recorded in `event_log`.

## 5. Mart tables

### In `demo.mart` (notebook, built from `demo.shop.*`, active purchases only)

| Mart | Grain | Measures / columns |
|---|---|---|
| `dim_items` | item | id/name/unit/current_stock/avg_cost/last_price/sale_price/is_active/created_at |
| `daily_sales` | sale_date | num_purchases, num_line_items, total_revenue, cash_revenue, credit_revenue, avg_line_value |
| `monthly_summary` | month | num_purchases, total_revenue, cash_revenue, credit_revenue, avg_line_value |
| `item_performance` | item_id | item_name, unit, num_purchases, total_qty, total_cost, avg/min/max unit_price, last_purchase_date |
| `credit_aging` | purchase_id | purchase_date, credit_amount, settled_amount, outstanding, aging_days, aging_bucket (`0-30`, `31-60`, `61-90`, `90+`) |
| `stock_balance` | item_id | total_purchased, total_reversed, net_movement, num_movements |
| `item_price_trend` | item_id + month | avg_price, min_price, max_price, num_purchases |
| `cash_credit_flow` | day | cash, credit, total, credit_pct |

### In `iceberg.shop_mart` (star schema, `gen_BookOfSales.py`)

- Dimensions: `dim_date` (date_key, full_date, year, quarter, month, day,
  weekday_name, is_weekend), `dim_product` (product_key, product_id,
  product_name, category, subcategory, size, unit_cost, list_price, is_active),
  `dim_customer` (customer_key, customer_id, full_name, gender, age_group,
  city, loyalty_tier, join_date), `dim_employee` (employee_key, employee_id,
  full_name, role, hire_date), `dim_payment_method` (payment_key, method_name).
- Fact: `fact_sales` (sale_line_key, order_id, order_line, date_key,
  product_key, customer_key, employee_key, payment_key, quantity, unit_price,
  discount_amount, gross_amount, net_amount, cost_amount, profit_amount,
  created_at).
- Generation volume: 2000 customers, 25 employees, 50,000 fact lines,
  date range 2023-01-01 to 2024-12-31, seed 42. Tables are rebuilt on each run
  (`reset_table` drops and recreates; namespace `shop_mart` created if absent).

## 6. Reporting views

### `views/vw_sales_performance.sql`

Trino view `iceberg.reporting.vw_sales_performance`, source
`iceberg.mart.daily_sales`. Columns:

- Dimensions: `sale_date`, `sale_year`, `sale_month`,
  `year_month` (`%Y-%m`), `day_of_week` (1=Monday..7=Sunday), `day_name`.
- Base measures passed through: `num_purchases`, `num_line_items`,
  `total_revenue`, `cash_revenue`, `credit_revenue`, `avg_line_value`.
- Derived: `average_order_value` (total_revenue / num_purchases),
  `items_per_order` (num_line_items / num_purchases), `cash_percentage`,
  `credit_percentage` (100 * revenue share of total).

### `gen-bookofsales.sql` (applied manually, not by `deploy_views.sh`)

Trino views in `iceberg.shop_mart`:

- `v_purchase_ledger` - denormalized fact joined to all dimensions.
- `v_daily_sales` - per `full_date`: orders, units, revenue, profit.
- `v_product_performance` - per product: units_sold, revenue, profit.

## 7. Deploy and run mechanics

- `deploy_views.sh` (run from `mvp-olap/`):
  1. `CREATE SCHEMA IF NOT EXISTS reporting` in catalog `iceberg` via `trino`.
  2. For every `views/*.sql`, pipes the file into
     `docker exec -i trino trino --catalog iceberg --schema reporting < file`.
  3. Lists tables in `iceberg.reporting`.
  New views only need a `views/vw_<name>.sql` file; no script edit needed.
  Every view SQL should be fully qualified and use `CREATE OR REPLACE VIEW`.
- `gen_BookOfSales.py` is run from the host (needs `pyiceberg`, `pyarrow`,
  `faker`) and talks to `localhost:8181` and `localhost:9000`, so the stack
  must be up.
- `notebooks/datamart.ipynb` is executed inside the `spark-iceberg` container
  via Jupyter on port 8888.

## 8. Repo file map

| Path | Purpose | Notes |
|---|---|---|
| `docker-compose.yml` | Active stack definition | Canonical |
| `docker-compose copy.yml` | Stale duplicate of an older compose | Legacy; ignore |
| `deploy_views.sh` | Applies `views/*.sql` to Trino | Executable |
| `views/vw_sales_performance.sql` | Reporting view | Depends on missing `iceberg.mart.daily_sales` |
| `trino/catalog/iceberg.properties` | Trino Iceberg REST catalog | Do not rename catalog |
| `gen_BookOfSales.py` | PyIceberg star-schema generator | Rebuilds tables |
| `gen-bookofsales.sql` | Star-schema Trino views | Manual apply |
| `notebooks/datamart.ipynb` | Ledger + mart generator | Contains destructive drop helper |
| `notebooks/.ipynb_checkpoints/` | Jupyter checkpoint | Auto-generated |
| `sheama/BookSalesPannel.md` | Domain spec (Persian) | Directory name is misspelled; treat as `schema` |
| `docker/` | Superset docker assets (stock Superset repo) | `docker/.env` holds dev config |
| `db/coffee_shop.duckdb/` | Empty directory; intended DuckDB file mount | Mount target expects a file |
| `warehouse/` | Mount point for Spark local warehouse | Likely empty |
| `coffee_shop_analytics.zip` | Archive of unknown contents | Untracked artifact; do not delete |
| `AGENTS.md`, `docs/`, `opencode.json` | Agent operating docs | Added 2026-12-20 |
| `docs/git-workflow.md` | Commit convention, staging rules, changelog categories | Added 2026-12-20 |
| `../CHANGELOG.md` | Categorized git history (title-only, generated) | Repo root; never edit by hand |
| `../scripts/update_changelog.py` | Rebuilds `CHANGELOG.md` from `git log` | stdlib only; `--check` validates |

Repo-root items outside this part (read-only reference): `../mvp-oltp/pannels/*.html`
(operational panel prototypes), `../utils/`, `../docker-compose.yml`.

## 9. Known gaps and drift (check before building on them)

| # | Gap | Effect | Suggested handling |
|---|---|---|---|
| 1 | Two data models coexist: ledger (`shop.*`/`mart.*`) and star schema (`shop_mart.*`) | Ambiguous source of truth for new work | Decide canonical model with the user; record in `decisions.md` |
| 2 | `views/vw_sales_performance.sql` reads `iceberg.mart.daily_sales`, which no script creates | Deploying the view fails or resolves to nothing | Align view source with chosen model; confirm before changing |
| 3 | Notebook uses Spark `demo` catalog, Trino reads REST catalog | Notebook tables may not appear in Trino/Superset | Verify in live stack, then route Spark writes through REST |
| 4 | `db/coffee_shop.duckdb` is a directory, not a file | Superset mount may fail or be an empty DB | Mention to user; do not silently replace data |
| 5 | `deploy_views.sh` applies only `views/`; `gen-bookofsales.sql` is manual | Star-schema views can drift from generator | Decide how to apply views (separate script or move files) |
| 6 | Superset dashboards/datasets live only in Postgres volume | Lost on `docker compose down -v`; not in git | Export via Superset UI/CLI if versioning is wanted |
| 7 | Working tree has deleted files `mvp-olap/generate_data.py`, `mvp-olap/t.py` | Git shows staged/unstaged deletions | Do not restore without asking |
| 8 | Local dev credentials in compose and `.env` | Insecure outside local | Do not spread to production config |
| 9 | No tests, CI, scheduler, or ingestion job | Changes only verified manually | Add verification commands to PR/plan; no pipeline assumptions |
| 10 | Working-tree `.gitignore` ends with `*` (pre-existing, uncommitted) | New files are ignored by git; staging needs `git add -f <path>` | Do not edit `.gitignore`; stage intended new paths explicitly |

## 10. Where new things go

- New reporting view: `views/vw_<name>.sql` (fully qualified
  `iceberg.reporting.vw_<name>`), then run `deploy_views.sh`.
- New mart: add a transform in the notebook (or a new script) writing
  `<catalog>.mart.<name>` with overwrite semantics; document it in section 5.
- New seed generator: a standalone script next to `gen_BookOfSales.py`, using
  the REST catalog config style already present, with reset/overwrite logic.
- New Trino catalog: `trino/catalog/<name>.properties`; never shadow `iceberg`.
- New docs/decisions: append to `docs/decisions.md`; update sections here.

## 11. Conventions

- Everything (docs, comments, SQL aliases) in English; UI text may be Persian.
- SQL: explicit column lists, `CREATE OR REPLACE VIEW`, fully qualified names,
  lowercase snake_case, views prefixed `vw_`.
- Date keys/dates: ISO `YYYY-MM-DD`; timestamps stored as text
  `YYYY-MM-DD HH:MM:SS` in the ledger model.
- Money: integer minor units in the ledger model. (Existing `avg_cost` is REAL
  per the spec; do not change schema types without agreement.)
- Idempotency: re-running generators/views must be safe (overwrite / replace).
- Validation: prefer querying via `docker exec -i trino trino ...` and pasting
  real output as evidence; never claim runtime state you did not check.
- Git/changelog: Conventional Commits, atomic commits, title-only categorized
  `CHANGELOG.md` generated from git history; full rules in
  `docs/git-workflow.md`.

## 12. Git history and changelog

- Commits follow `docs/git-workflow.md`: `type(scope): summary`, one logical
  change per commit, explicit staging, direct on `main`.
- `CHANGELOG.md` at the repo root is generated by `scripts/update_changelog.py`
  from non-merge commits, grouped into Breaking Changes, Features, Bug Fixes,
  Data & Schema, Performance, Refactoring, Documentation, Tests, Maintenance,
  Reverts, Other. Only one-line titles, no descriptions.
- After every change commit, regenerate the changelog and commit it as
  `docs(changelog): record <short-hash>` (excluded from the generated log).
- Legacy history (before 2026-12-20) is backfilled as-is and never rewritten.
