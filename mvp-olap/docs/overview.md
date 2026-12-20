# Overview - Coffee Shop OLAP MVP

This directory (`mvp-olap/`) is the analytics (OLAP) side of a coffee-shop
ledger project. It is a local Docker lakehouse organized as a set of
completely independent data marts, each owning its own synthetic data,
schema documentation, insight backlog, and Trino analytical views.

## What this is

A local, Docker-based lakehouse for a coffee shop:

- Independent data mart packages under `data_marts/<mart_slug>/`, each with
  exactly four files: `generator.py`, `schema.md`, `insights.md`, `mart.sql`.
- Each mart owns its own Iceberg schema `iceberg.<mart_slug>` and all physical
  tables/data it needs, written through the Iceberg REST catalog to RustFS.
- Analytical views live in the same mart schema and are created/replaced by
  Trino from `mart.sql`; Trino never creates or modifies physical tables/data.
- Apache Superset is the read-only BI / dashboard layer, querying Trino.
- Legacy shared-schema assets are archived under `legacy/`; live legacy
  schemas are left untouched and are not consumed by new marts.

All data is fake / seed data today. There is no live ingestion from the
operational panel yet, and insight discovery / Superset dashboard generation
are deferred stages.

## Why it exists (questions it should answer)

- Revenue per day / month, number of purchases, average line value.
- Cash vs credit share of sales.
- Item performance: quantity bought, total cost, average / min / max unit
  price, last purchase date.
- Outstanding credit (aging buckets).
- Stock balance from the movement ledger.
- Purchase price trends per item over time.

Eventually the shop owner should see these in Superset with a Persian/Jalali
display, while data stays Gregorian ISO in storage.

## End-to-end flow (intended)

```text
  data_marts/<mart_slug>/generator.py
        |
        |  writes own physical tables via REST catalog
        v
  Iceberg tables  ->  RustFS (S3) via Iceberg REST catalog
        |
        v
  Trino catalog "iceberg"  (trino/catalog/iceberg.properties)
        |
        |  mart.sql -> CREATE OR REPLACE VIEW in iceberg.<mart_slug>
        v
  Analytical views v_*  ->  Apache Superset (superset_app on :8088, read-only)
```

Stage separation:

1. `insights.md` documents WHAT to analyze (future Business Insight Discovery
   agent output; template in `docs/templates/insights.md`).
2. `mart.sql` implements HOW through Trino views over the mart's own tables.
3. A future dashboard-generation agent only converts existing insights and
   views into Superset datasets, charts, dashboards, and a dashboard ZIP; it
   must not invent insights/KPIs or write analytical SQL.

Two outputs stay separate:

- the four-file data mart core package under `data_marts/<mart_slug>/`
  (optionally archived by `scripts/package_mart.sh` into
  `dist/marts/<mart_slug>.zip`);
- a future Superset-compatible dashboard ZIP.

`coffee_shop_analytics.zip` is unrelated to both and must remain completely
untouched.

## Components in this repo

| Part | Location | Role |
|---|---|---|
| Docker stack | `docker-compose.yml` | Spark, Iceberg REST, RustFS, Trino, Superset, Postgres, Redis |
| Independent marts | `data_marts/<mart_slug>/` | Four-file core packages (8 marts present) |
| Mart framework scripts | `scripts/validate_mart.py`, `scripts/deploy_mart.sh`, `scripts/package_mart.sh` | Validate four-file packages, optional deploy convenience, package core files |
| Insight template | `docs/templates/insights.md` | Required fields for future Business Insight Discovery output |
| Trino catalog | `trino/catalog/iceberg.properties` | REST catalog pointing at `rest:8181` + `s3://warehouse/` |
| Legacy archive | `legacy/` | Archived old notebook/generators/views; read-only reference |
| Domain specification | `sheama/BookSalesPannel.md` | Persian spec of the ledger tables and business rules |
| Superset config | `docker/` | Stock Superset docker bootstrap + local overrides |
| Git history / changelog | `../CHANGELOG.md`, `../scripts/update_changelog.py`, `docs/git-workflow.md` | Title-only committed changes log generated from Conventional Commits, grouped by category |

## Current state (verified live on 2026-12-20)

Present and verified in the repo and local stack:

- Eight independent data marts, each with exactly four files:
  `sales_star_schema`, `daily_sales`, `monthly_summary`, `item_performance`,
  `credit_aging`, `stock_balance`, `item_price_trend`, `cash_credit_flow`.
- Each mart's `generator.py` runs against the REST catalog and overwrites its
  own tables in `iceberg.<mart_slug>` without dropping tables.
- Each mart's `mart.sql` applies cleanly in Trino and creates `v_*` views in
  `iceberg.<mart_slug>`; all views were queried successfully.
- `scripts/validate_mart.py --all` reports `OK` for all eight packages.
- Legacy model files were moved to `legacy/` (with one root-owned notebook
  copy preserved there because the original could not be unlinked). Legacy
  live schemas (`iceberg.shop`, `iceberg.mart`, `iceberg.shop_mart`,
  `iceberg.reporting`) were left untouched.
- `coffee_shop_analytics.zip` is untouched.
- Git workflow and changelog automation: repo-root `CHANGELOG.md` is generated
  from git history and groups one-line commit titles into features, fixes, and
  other categories; rules live in `docs/git-workflow.md`.

Not implemented yet:

- Actual business insight analysis in `insights.md` (templates only).
- Superset database connection, datasets, charts, dashboards, or export ZIP.
- Fine-grained Trino access control / authentication (proposed in
  `docs/architecture.md`; not applied).
- Live data sync from the operational panel, scheduling, tests, CI.

## Scope of this MVP

In scope:

- A reproducible local lakehouse stack.
- Independent data marts with their own synthetic data, docs, insights
  template, and Trino analytical views.
- Clear, text-based documentation that agents keep up to date.
- Validation and packaging rules for the four-file core package.

Out of scope (for now, do not start without an explicit request):

- Actual insight discovery output or legal/business insight analysis.
- Generating Superset dashboards or dashboard ZIPs.
- Production deployment, auth, TLS, secret management (access-control design
  is documented only; implementation needs explicit approval).
- Real-time ingestion, streaming, or orchestration (Airflow etc.).
- Real currency conversion (only display labels exist in the ledger spec).

## Domain rules that shape the data

Source: `sheama/BookSalesPannel.md` (keep as the domain reference; it is not
edited casually).

- Dates are stored Gregorian as `YYYY-MM-DD`; Jalali conversion only at
  display time.
- Money is stored as integer amounts in the smallest currency unit in
  ledger-shaped marts; the star-schema mart uses decimal amounts as documented
  in its own `schema.md`.
- Booleans are stored as `INTEGER` 0 / 1 in ledger-shaped marts (star-schema
  mart uses boolean fields as documented in `schema.md`).
- Deletes are soft: records keep their row, status changes (`status=deleted`
  on purchases, `is_active=0` on items), and `event_log` records the change.
- Cash / credit is chosen per purchase line (`purchase_items.payment_type`),
  and credit is settled through `credit_settlements`.
- `price_history` and `stock_movements` exist to make cost, price trend, and
  inventory auditable; deleting a purchase is supposed to be reversible.

## Glossary

- **Data mart package** - `data_marts/<mart_slug>/` with exactly four files:
  `generator.py`, `schema.md`, `insights.md`, `mart.sql`.
- **Mart schema** - `iceberg.<mart_slug>`, owned exclusively by that mart.
- **Generator** - `generator.py`; owns physical table creation and synthetic
  data through the REST catalog/object storage.
- **Analytical view** - Trino view `iceberg.<mart_slug>.v_*` created by
  `mart.sql`, consumed by Superset.
- **`insights.md`** - WHAT to analyze, produced by the future Business Insight
  Discovery agent from `schema.md` and generated data information.
- **Core package ZIP** - optional archive of exactly the four mart files under
  `dist/marts/<mart_slug>.zip`.
- **Dashboard ZIP** - future separate Superset-compatible export; not part of
  the core package.
- **Legacy archive** - `legacy/`; archived old notebook/generators/views kept
  read-only.
- **REST catalog** - Iceberg catalog service (`rest` container) that lets
  engines share tables stored in `s3://warehouse/`.
- **Iceberg catalog "iceberg"** - the Trino catalog name configured in
  `trino/catalog/iceberg.properties`.
- **Legacy schemas** - untouched live namespaces `iceberg.shop`,
  `iceberg.mart`, `iceberg.shop_mart`, `iceberg.reporting`; not consumed by
  new marts.
