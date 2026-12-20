# Architecture - Coffee Shop OLAP MVP

Reference of what exists where, how data moves, and which gaps are known.
Status: updated 2026-12-20; the independent data marts and their Trino views
were generated and queried live in the local stack.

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
by RustFS. All new mart physical tables are written through this REST catalog
(`http://localhost:8181` from host, `http://rest:8181` inside Docker) into
`s3://warehouse/`. Catalog name in Trino SQL: `iceberg`.

### B) Legacy Spark `demo` catalog (archived)

The old notebook used Spark catalog `demo` and local `/home/iceberg/warehouse`.
That workflow is archived under `legacy/` and is not used by new marts. Any
future Spark job that needs Trino/Superset visibility must write through the
REST catalog, not a local Hadoop catalog.

## 3. Independent data mart packages

Canonical structure:

```text
data_marts/<mart_slug>/
  generator.py   # physical tables + synthetic data in iceberg.<mart_slug>
  schema.md      # complete schema documentation for this mart
  insights.md    # WHAT to analyze (future insight-discovery output)
  mart.sql       # HOW: Trino CREATE OR REPLACE VIEW statements only
```

Rules:

- Every mart package contains **exactly** these four non-empty files. The
  validator rejects missing or extra files.
- One package = one independent mart owning schema `iceberg.<mart_slug>`.
- Zero dependencies on other marts or legacy shared schemas (`shop`, `mart`,
  `shop_mart`, `reporting`). `generator.py`, `mart.sql`, and `schema.md` must
  only reference the mart's own schema.
- `generator.py` owns physical table creation and synthetic data; it declares
  `MART_SCHEMA = "<mart_slug>"` and uses the REST catalog with fixed seed and
  Iceberg overwrite semantics (no drops).
- `mart.sql` contains analytical `CREATE OR REPLACE VIEW` definitions only,
  fully qualified to `iceberg.<mart_slug>`. Trino must never create, alter,
  modify, or drop physical tables or data.
- `insights.md` documents WHAT to analyze; `mart.sql` implements HOW. They are
  separate responsibilities (see section 5).
- Views use lowercase snake_case and the `v_*` naming convention
  (for example `iceberg.daily_sales.v_sales_performance`).

## 4. Data marts currently present

All eight marts exist in the repo, have been generated through the REST
catalog, and have their views applied in Trino.

| Mart (`iceberg.<mart_slug>`) | Physical tables | Views in `mart.sql` |
|---|---|---|
| `sales_star_schema` | `dim_date`, `dim_product`, `dim_customer`, `dim_employee`, `dim_payment_method`, `fact_sales` | `v_purchase_ledger`, `v_daily_sales`, `v_product_performance` |
| `daily_sales` | `purchases`, `purchase_items` | `v_daily_sales`, `v_sales_performance` |
| `monthly_summary` | `purchases`, `purchase_items` | `v_monthly_summary` |
| `item_performance` | `items`, `purchases`, `purchase_items` | `v_dim_items`, `v_item_performance` |
| `credit_aging` | `purchases`, `credit_settlements` | `v_credit_aging` |
| `stock_balance` | `stock_movements` | `v_stock_balance` |
| `item_price_trend` | `price_history` | `v_item_price_trend` |
| `cash_credit_flow` | `purchases` | `v_cash_credit_flow` |

Each mart's exact columns, grains, types, and business rules are documented in
its own `schema.md`. Generated volumes (verified 2026-12-20) include:
`sales_star_schema.fact_sales` = 50,000 lines, `dim_customer` = 2,000,
`dim_employee` = 25; ledger-shaped marts use 1,000 purchases with seed 42;
`item_price_trend` has 3,000 price records.

The legacy star-schema and reporting views from `gen-bookofsales.sql` and
`views/vw_sales_performance.sql` are replaced by these mart-owned views and are
archived under `legacy/`.

## 5. Stages and agent boundaries

```text
schema.md + generated data information
        |
        |  future Business Insight Discovery agent
        v
insights.md  (WHAT: priority, question, purpose, KPIs, columns, visual needs)
        |
        |  BI SQL implementation
        v
mart.sql     (HOW: Trino CREATE OR REPLACE VIEW in iceberg.<mart_slug>)
        |
        |  future dashboard-generation agent
        v
Superset datasets/charts/dashboards + dashboard ZIP (separate output)
```

- `insights.md` template lives at `docs/templates/insights.md`. Required fields:
  priority, insight name, business question, description/purpose, KPI formulas,
  required columns/dimensions, analytical requirements, recommended
  visualization, Superset color/layout requirements.
- Current implementation agents must not invent business insights in
  `insights.md`; that is the future insight-discovery agent's job.
- The dashboard-generation agent only converts existing `insights.md` entries
  and existing Trino views into Superset resources and a Superset-compatible
  dashboard ZIP. It must not invent insights/KPIs or write analytical SQL.
- Two outputs stay separate: the four-file core package and the future
  dashboard ZIP. `scripts/package_mart.sh` packages only the four core files
  into `dist/marts/<mart_slug>.zip`; it must never touch
  `coffee_shop_analytics.zip` or produce a dashboard ZIP.

## 6. Deploy and run mechanics

All commands run from `mvp-olap/` with the base stack up:

```bash
# validate one package or all packages (exactly four files, own-schema refs,
# CREATE OR REPLACE VIEW only, no physical writes in mart.sql)
python3 scripts/validate_mart.py <mart_slug>
python3 scripts/validate_mart.py --all

# optional convenience: validate -> run generator.py -> apply mart.sql ->
# list objects in iceberg.<mart_slug>
PYTHON_BIN=python3 ./scripts/deploy_mart.sh <mart_slug>

# manual equivalent for one mart
python3 data_marts/<mart_slug>/generator.py
docker exec -i trino trino --catalog iceberg --schema <mart_slug> \
  < data_marts/<mart_slug>/mart.sql

# query a mart view through Trino
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.<mart_slug>.v_<name> LIMIT 5"

# package exactly the four core files into dist/marts/<mart_slug>.zip
./scripts/package_mart.sh <mart_slug>
```

- `generator.py` requires `pyiceberg` and `pyarrow` in the chosen Python
  environment (the original host `python3` may not have them; verified in a
  local virtual environment during migration). The four core files are
  self-contained and do not require the shell scripts.
- `deploy_mart.sh` is optional convenience, not mandatory.
- Re-running generators overwrites data through Iceberg table overwrites;
  re-running `mart.sql` replaces views. No source drops or purges.

## 7. Legacy archive and live legacy schemas

Archived under `legacy/` (read-only reference; do not execute or edit):

- `legacy/gen_BookOfSales.py` (old shared `iceberg.shop_mart` generator)
- `legacy/gen-bookofsales.sql` (old `iceberg.shop_mart` views)
- `legacy/deploy_views.sh` (old `iceberg.reporting` view deployer)
- `legacy/views/vw_sales_performance.sql` (old reporting view)
- `legacy/notebooks/datamart.ipynb` (archived copy of the old ledger/mart
  notebook; the original `notebooks/datamart.ipynb` is root-owned and could
  not be unlinked by the local user, so it remains in place and must not be
  executed)

Live legacy namespaces (`iceberg.shop`, `iceberg.mart`, `iceberg.shop_mart`,
`iceberg.reporting`) still exist in the catalog and were left untouched. New
marts do not read or write them. Dropping/purging legacy objects requires
explicit approval of the exact statement and target.

`sheama/BookSalesPannel.md` remains the domain reference.
`coffee_shop_analytics.zip` remains in place, completely untouched.

## 8. Security and access control (proposed, NOT applied)

Current live state (investigated 2026-12-20):

- Trino server/CLI version 484; Trino runs unauthenticated with only
  `trino/catalog/iceberg.properties` and no `/etc/trino/access-control.properties`,
  no `iceberg.security` setting, and no grants (`SHOW GRANTS` empty).
- The REST catalog fixture is unauthenticated on port 8181 and stores metadata
  in JDBC SQLite (`jdbc:sqlite:/tmp/iceberg_catalog.db`); warehouse is
  `s3://warehouse/`. View endpoints are exposed (Trino stores views as
  `SECURITY DEFINER` with metadata locations under `s3://warehouse/`).
- Because REST and S3 credentials are locally hardcoded/unauthenticated, direct
  REST/S3 access remains a residual isolation limitation even if Trino is
  locked down.

Why not a blanket `iceberg.security=READ_ONLY`:

- Trino needs metadata writes to create/replace views in the mart schema, so a
  blanket read-only setting would block the view deployment path.
- Trino's built-in file-based access control cannot distinguish `CREATE VIEW`
  from `CREATE TABLE`/`DROP TABLE`/`ALTER TABLE` for ownership grants (all use
  the `OWNERSHIP` privilege) and cannot sufficiently restrict table procedures.
- OPA (or an equivalent external policy engine) is the recommended direction
  because it can evaluate statement-level/contextual rules. Implementing it
  requires adding authentication and an OPA service/config, which is not
  approved and not applied.

Proposed permissions (future, after auth/OPA design approval):

- Per-mart BI deployment identity: can create/replace views only in its own
  `iceberg.<mart_slug>` schema, and cannot modify physical tables/data.
- Superset identity: can query views read-only (SELECT only), no DDL/DML.
- No Trino identity may create/modify/delete physical tables or data in
  mart schemas.
- No cross-mart write identity; no identity can write across mart schemas.

Until that is implemented, isolation relies on process controls: generator-owned
table writes, validator-enforced own-schema references, Trino-only view DDL in
`mart.sql`, no physical writes from Trino in working rules, and review.

## 9. Repo file map

| Path | Purpose | Notes |
|---|---|---|
| `data_marts/<mart_slug>/` | Independent four-file data mart packages | 8 marts present |
| `data_marts/README.md` | Package layout and commands | Outside individual packages |
| `data_marts/*/generator.py` | Per-mart physical tables + synthetic data | REST catalog, overwrite, fixed seed |
| `data_marts/*/mart.sql` | Per-mart Trino analytical views | `CREATE OR REPLACE VIEW`, own schema only |
| `data_marts/*/schema.md` | Per-mart schema/grain/business rules | Keep aligned with generator |
| `data_marts/*/insights.md` | Per-mart insight backlog template | Do not invent insights yet |
| `docs/templates/insights.md` | Required insight entry template | Future insight-discovery output |
| `scripts/validate_mart.py` | Four-file + isolation validation | Rejects missing/extra files |
| `scripts/deploy_mart.sh` | Optional validate/generate/apply convenience | Not mandatory for core files |
| `scripts/package_mart.sh` | Packages four core files to `dist/marts/` | Never includes dashboard ZIP |
| `legacy/` | Archived old notebook/generators/views | Read-only reference; do not execute |
| `legacy/README.md` | Archive map and warnings | Includes ZIP protection |
| `docker-compose.yml` | Active stack definition | Canonical |
| `docker-compose copy.yml` | Stale duplicate of an older compose | Legacy; ignore |
| `trino/catalog/iceberg.properties` | Trino Iceberg REST catalog | Do not rename catalog |
| `sheama/BookSalesPannel.md` | Domain spec (Persian) | Directory name is misspelled; treat as `schema` |
| `docker/` | Superset docker assets (stock Superset repo) | `docker/.env` holds dev config |
| `db/coffee_shop.duckdb/` | Empty directory; intended DuckDB file mount | Mount target expects a file |
| `warehouse/` | Mount point for Spark local warehouse | Likely empty |
| `coffee_shop_analytics.zip` | Archive of unknown contents | Untouched; never delete/modify/move/unpack/include |
| `notebooks/` | Legacy notebook mount/checkpoints | Original root-owned notebook remains; archived copy in `legacy/` |
| `AGENTS.md`, `docs/`, `opencode.json` | Agent operating docs | Updated 2026-12-20 |
| `../CHANGELOG.md` | Categorized git history (title-only, generated) | Repo root; never edit by hand |
| `../scripts/update_changelog.py` | Rebuilds `CHANGELOG.md` from `git log` | stdlib only; `--check` validates |

Repo-root items outside this part (read-only reference): `../mvp-oltp/pannels/*.html`
(operational panel prototypes), `../utils/`, `../docker-compose.yml`.

## 10. Known gaps and drift (check before building on them)

| # | Gap | Effect | Suggested handling |
|---|---|---|---|
| 1 | Trino/REST unauthenticated; fine-grained access control not implemented | Any client could bypass intended read-only/view-only rules | Implement auth + OPA only after explicit approval; see section 8 |
| 2 | Legacy live schemas still exist (`iceberg.shop`, `mart`, `shop_mart`, `reporting`) | Old data remains queryable but is not part of new marts | Keep isolated; drop only with explicit exact-statement approval |
| 3 | `notebooks/datamart.ipynb` original remains root-owned | Cannot move/unlink without elevated permission; archived copy exists in `legacy/notebooks/` | Do not execute original; ask user/admin if original path must be removed |
| 4 | `db/coffee_shop.duckdb` is a directory, not a file | Superset mount may fail or be an empty DB | Mention to user; do not silently replace data |
| 5 | Superset dashboards/datasets live only in Postgres volume; none in repo | Lost on `docker compose down -v`; not versioned | Future dashboard-generation stage must create/export separate assets |
| 6 | `insights.md` files contain only templates | No business insights/KPIs discovered yet | Future Business Insight Discovery agent fills them from `schema.md` and data |
| 7 | Working tree has unrelated `.gitignore` modification and deleted `generate_data.py` / `t.py` | Must not be committed with task work | Leave untouched; report if asked |
| 8 | Local dev credentials in compose and `.env` | Insecure outside local | Do not spread to production config |
| 9 | No tests, CI, scheduler, or ingestion job | Changes verified manually/live | Add verification commands to PR/plan; no pipeline assumptions |
| 10 | Working-tree `.gitignore` ends with `*` (pre-existing, uncommitted) | New files ignored by git; staging needs `git add -f <path>` | Do not edit `.gitignore`; stage intended new paths explicitly |
| 11 | `coffee_shop_analytics.zip` is untracked/ignored and must stay untouched | Accidental ZIP operations could corrupt requirement | Never delete, modify, move, replace, unpack, or package it |

## 11. Where new things go

- New data mart: create `data_marts/<mart_slug>/` with exactly the four files;
  run validator; optionally deploy with `scripts/deploy_mart.sh`.
- New insight template: `docs/templates/insights.md` (future insight agent
  fills each mart's `insights.md`; current agents do not invent insights).
- New analytical view: add `CREATE OR REPLACE VIEW
  iceberg.<mart_slug>.v_<name>` statements to that mart's `mart.sql` only.
- New generator: self-contained `generator.py` in that mart package using the
  REST catalog config style already present, `MART_SCHEMA = "<mart_slug>"`,
  fixed seed, and overwrite semantics.
- New core package archive: `./scripts/package_mart.sh <mart_slug>` ->
  `dist/marts/<mart_slug>.zip` (exactly the four files).
- New Trino catalog: `trino/catalog/<name>.properties`; never shadow `iceberg`.
- New docs/decisions: append to `docs/decisions.md`; update sections here.

## 12. Conventions

- Everything (docs, comments, SQL aliases) in English; UI text may be Persian.
- Reply to the user in English (explicit requirement).
- SQL: explicit column lists, `CREATE OR REPLACE VIEW`, fully qualified
  `iceberg.<mart_slug>.<object>` names, lowercase snake_case, new mart views
  prefixed `v_`.
- Date keys/dates: ISO `YYYY-MM-DD`; timestamps stored as text
  `YYYY-MM-DD HH:MM:SS` in ledger-shaped marts.
- Money: integer minor units in ledger-shaped marts; star-schema mart uses
  `decimal(10,2)` as documented in its `schema.md`. Existing `avg_cost` is
  REAL/double per the spec; do not change schema types without agreement.
- Idempotency: re-running generators/views must be safe (overwrite / replace).
- Validation: prefer `python3 scripts/validate_mart.py --all` and querying via
  `docker exec -i trino trino ...` with real output as evidence; never claim
  runtime state you did not check.
- Git/changelog: Conventional Commits, atomic commits, title-only categorized
  `CHANGELOG.md` generated from git history; full rules in
  `docs/git-workflow.md`.

## 13. Git history and changelog

- Commits follow `docs/git-workflow.md`: `type(scope): summary`, one logical
  change per commit, explicit staging, direct on `main`.
- `CHANGELOG.md` at the repo root is generated by `scripts/update_changelog.py`
  from non-merge commits, grouped into Breaking Changes, Features, Bug Fixes,
  Data & Schema, Performance, Refactoring, Documentation, Tests, Maintenance,
  Reverts, Other. Only one-line titles, no descriptions.
- After every change commit, regenerate the changelog and commit it as
  `docs(changelog): record <short-hash>` (excluded from the generated log).
- Legacy history (before 2026-12-20) is backfilled as-is and never rewritten.
