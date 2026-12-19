# Overview - Coffee Shop OLAP MVP

This directory (`mvp-olap/`) is the analytics (OLAP) side of a coffee-shop
ledger project. The project will grow; this MVP proves the end-to-end path from
operational ledger data to business-facing analytics.

## What this is

A local, Docker-based lakehouse for a coffee shop:

- Operational-shaped source tables (items, purchases, purchase lines, price
  history, stock movements, credit settlements, event log, settings).
- Iceberg tables stored in an S3-compatible object store (RustFS) via an
  Iceberg REST catalog.
- Aggregated mart tables for reporting.
- Trino as the SQL query layer, exposing reporting views.
- Apache Superset as the BI / dashboard layer for the shop owner.

All data is fake / seed data today. There is no live ingestion from the
operational panel yet.

## Why it exists (questions it should answer)

- Revenue per day / month, number of purchases, average line value.
- Cash vs credit share of sales.
- Item performance: quantity bought, total cost, average / min / max unit
  price, last purchase date.
- Outstanding credit (aging buckets).
- Stock balance from the movement ledger.
- Purchase price trends per item over time.

Eventually the shop owner should see this in Superset with a Persian/Jalali
display, while data stays Gregorian ISO in storage.

## End-to-end flow (intended)

```text
  mvp-oltp panel  (repo root, plain HTML prototype - external to this part)
        |
        |  live sync = NOT implemented yet
        v
  Spark + Jupyter notebooks / PyIceberg scripts
        |
        v
  Iceberg tables  ->  RustFS (S3) via Iceberg REST catalog
        |
        v
  Trino catalog "iceberg"  (trino/catalog/iceberg.properties)
        |
        v
  Apache Superset (superset_app on :8088)
```

Layering inside the warehouse: raw ledger (`shop.*`) -> marts (`mart.*`) ->
Trino reporting views (`reporting.vw_*`). See `docs/architecture.md` for the
exact namespaces and the current model drift.

## Components in this repo

| Part | Location | Role |
|---|---|---|
| Docker stack | `docker-compose.yml` | Spark, Iceberg REST, RustFS, Trino, Superset, Postgres, Redis |
| Notebook dataset | `notebooks/datamart.ipynb` | Generates the ledger model (`shop.*`) and marts (`mart.*`) |
| Star-schema generator | `gen_BookOfSales.py` | Generates a second, dimensional model in `iceberg.shop_mart` |
| Star-schema views | `gen-bookofsales.sql` | Three Trino views over `iceberg.shop_mart` |
| Reporting view | `views/vw_sales_performance.sql` | Superset-facing sales metrics view |
| View deploy script | `deploy_views.sh` | Creates `iceberg.reporting` schema and applies `views/*.sql` |
| Trino catalog | `trino/catalog/iceberg.properties` | REST catalog pointing at `rest:8181` + `s3://warehouse/` |
| Domain specification | `sheama/BookSalesPannel.md` | Persian spec of the ledger tables and business rules |
| Superset config | `docker/` | Stock Superset docker bootstrap + local overrides |
| Git history / changelog | `../CHANGELOG.md`, `../scripts/update_changelog.py`, `docs/git-workflow.md` | Title-only committed changes log generated from Conventional Commits, grouped by category |

## Current state (as found on 2026-12-20, Docker was NOT running)

Present in the repo:

- The full compose stack and Superset docker assets.
- `notebooks/datamart.ipynb`: defines 9 `demo.shop.*` tables, 8 `demo.mart.*`
  tables, and a destructive drop helper. Seed parameters: 100 items,
  1000 purchases, seed 42.
- `gen_BookOfSales.py`: PyIceberg generator for `iceberg.shop_mart` with
  `dim_date`, `dim_product`, `dim_customer`, `dim_employee`,
  `dim_payment_method`, `fact_sales` (50,000 lines, 2023-01-01..2024-12-31).
- `gen-bookofsales.sql`: `v_purchase_ledger`, `v_daily_sales`,
  `v_product_performance` in `iceberg.shop_mart`.
- `views/vw_sales_performance.sql` + `deploy_views.sh`.
- No Superset dashboards, datasets, or database connections are stored in the
  repo. Superset metadata lives in the Postgres volume (`db_home`), so BI work
  done in the UI is not version-controlled.
- Git workflow and changelog automation: repo-root `CHANGELOG.md` is generated
  from git history and groups one-line commit titles into features, fixes, and
  other categories; rules live in `docs/git-workflow.md`.

Not implemented yet:

- A single, consistent data model (two competing models exist - see
  `docs/architecture.md`, "Known gaps").
- Spark writing to the same Iceberg catalog that Trino reads.
- A `iceberg.mart` schema, even though `views/vw_sales_performance.sql`
  selects from `iceberg.mart.daily_sales`.
- Live data sync from the operational panel, scheduling, tests, CI.

## Scope of this MVP

In scope:

- A reproducible local lakehouse stack.
- Seed data that follows the ledger spec.
- Mart tables and at least one Trino reporting view for Superset.
- Clear, text-based documentation that agents keep up to date.

Out of scope (for now, do not start without an explicit request):

- Production deployment, auth, TLS, secret management.
- Real-time ingestion, streaming, or orchestration (Airflow etc.).
- Real currency conversion (only display labels exist in the ledger spec).
- More dashboards / charts / visual design work.

## Domain rules that shape the data

Source: `sheama/BookSalesPannel.md` (keep as the domain reference; it is not
edited casually).

- Dates are stored Gregorian as `YYYY-MM-DD`; Jalali conversion only at
  display time.
- Money is stored as integer amounts in the smallest currency unit.
- Booleans are stored as `INTEGER` 0 / 1.
- Deletes are soft: records keep their row, status changes (`status=deleted`
  on purchases, `is_active=0` on items), and `event_log` records the change.
- Cash / credit is chosen per purchase line (`purchase_items.payment_type`),
  and credit is settled through `credit_settlements`.
- `price_history` and `stock_movements` exist to make cost, price trend, and
  inventory auditable; deleting a purchase is supposed to be reversible.

## Glossary

- **Ledger model** - the `shop.*` tables that mirror the operational panel.
- **Mart** - pre-aggregated Iceberg tables for reporting.
- **Reporting view** - a Trino view in schema `reporting`, consumed by Superset.
- **REST catalog** - Iceberg catalog service (`rest` container) that lets
  engines share tables stored in `s3://warehouse/`.
- **Iceberg catalog "iceberg"** - the Trino catalog name configured in
  `trino/catalog/iceberg.properties`.
- **`demo` catalog** - the Spark session catalog used by the notebook.
