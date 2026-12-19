# Coffee Shop OLAP MVP - OpenCode Agent Guide

This folder (`mvp-olap/`) is the analytics (OLAP) part of a coffee-shop ledger
project. It is a local Docker lakehouse MVP that will grow step by step. This
file is the operating contract for any AI agent (OpenCode) working here.

All paths below are relative to `mvp-olap/`.

## Read this first (every task, before planning)

OpenCode auto-loads this `AGENTS.md`; `opencode.json` also injects the four
project docs on every session. Still, explicitly read them in this order
before producing a plan:

1. `docs/overview.md` - what the MVP does, current state, scope, glossary.
2. `docs/architecture.md` - services, catalogs, layers, schemas, file map,
   known gaps.
3. `docs/must-do.md` - required workflow, conventions, definition of done.
4. `docs/must-not.md` - hard prohibitions (never violate these).
5. Latest entries in `docs/decisions.md` - open questions and recorded
   requirements.

If anything is missing or contradicts the repo, say so before acting. Do not
assume a table, column, view, or running container exists; check.

## Rhythm for every task

```text
1. LOAD      the docs above (already in context)
2. INSPECT   git status --short ; docker ps ; if Trino is up, SHOW SCHEMAS /
             SHOW TABLES in iceberg
3. PLAN      goal, files, layer(s), data-model impact, verification, risks.
             Ask only for destructive / irreversible / model-choice decisions.
4. CHANGE    smallest vertical slice, in layer order:
             ledger/shop -> mart -> reporting view -> Superset
5. VERIFY    run the change or closest check; capture real output
6. RECORD    append new requirements/decisions to docs/decisions.md; update
             affected docs when structure/naming/commands change
7. REPORT    files changed, verification evidence, open questions
```

Never present unverified work as done. If the stack is down or a dependency is
missing, state exactly what could not be checked.

## Non-negotiables (summary - full list in `docs/must-not.md`)

- Do not destroy data or volumes: no `docker compose down -v`, no volume
  removal, no DROP/PURGE, do not execute the notebook's
  `drop_namespace_with_views("demo.shop")` cell.
- Do not reset/restore/revert git state; do not touch deleted files
  `generate_data.py` / `t.py`; do not commit/push unless asked.
- Do not edit legacy/reference files: `docker-compose copy.yml`,
  `../mvp-oltp/**`, `docker/**` upstream assets, or rename catalogs/ports
  others depend on (`iceberg` Trino catalog, ports 8080 Trino / 8081 Spark UI /
  8181 REST / 9000 S3 / 8088 Superset).
- Do not invent a third data model or rename namespaces; ledger
  (`demo.shop` / `demo.mart`) and star schema (`iceberg.shop_mart`) coexist and
  the canonical one is still OPEN (see `decisions.md`).
- Do not write to Iceberg from Trino; Trino is read-only reporting. Data that
  Trino/Superset must see is written through the REST catalog
  (`localhost:8181`, warehouse `s3://warehouse/`).
- Do not put ETL logic in Superset. Do not change schemas or fixture
  parameters as a hidden side effect.
- Do not add services/ports/dependencies without plan and approval.
- Do not pretend gaps are fixed: `views/vw_sales_performance.sql` reads
  `iceberg.mart.daily_sales`, which nothing in the repo creates yet.

## Current focus (baseline: 2026-12-20)

- Documentation baseline created. No code or data changed.
- Docker was NOT running during doc creation; commands below were not
  verified live in that session.
- Open items blocking feature work (details in `docs/decisions.md`):
  1. Pick the canonical model (ledger vs star schema).
  2. Verify/align Spark catalog with the Trino REST catalog.
  3. Decide where `iceberg.mart.daily_sales` comes from.

## Map of this part

| Path | What it is |
|---|---|
| `docker-compose.yml` | Active stack: Spark, Iceberg REST, RustFS, Trino, Superset (Postgres, Redis) |
| `gen_BookOfSales.py` | PyIceberg generator for `iceberg.shop_mart` star schema |
| `gen-bookofsales.sql` | 3 Trino views over `iceberg.shop_mart` (manual apply) |
| `notebooks/datamart.ipynb` | Ledger + mart generator (`demo.shop`, `demo.mart`); has destructive drop cell |
| `views/` + `deploy_views.sh` | Trino reporting views applied into `iceberg.reporting` |
| `trino/catalog/iceberg.properties` | Trino Iceberg REST catalog (`iceberg`) |
| `sheama/BookSalesPannel.md` | Domain spec of the ledger tables (read-only reference) |
| `docker/` | Stock Superset Docker assets + local dev `.env` |
| `docs/` | Agent docs: overview, architecture, must-do, must-not, decisions |

## Commands

Run from `mvp-olap/`. Check `docker ps` before assuming any of these can run.

```bash
# start the local stack
docker compose up -d

# check what is running
docker ps --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'

# apply reporting views (uses container "trino")
./deploy_views.sh

# query Trino from the CLI
docker exec -i trino trino --catalog iceberg --schema reporting \
  --execute "SHOW TABLES"

# generate the star-schema dataset (host needs pyiceberg, pyarrow, faker;
# stack must be up: REST on localhost:8181, S3 on localhost:9000)
python gen_BookOfSales.py
```

UIs: Superset http://localhost:8088, Trino http://localhost:8080, Spark UI
http://localhost:8081, Jupyter http://localhost:8888, RustFS console
http://localhost:9001.

## Language

Write docs, code comments, SQL, and reports in English. Reply to the user in
the language they use (the user requested English).

## Maintaining these docs

The user adds requirements gradually. Whenever they give a new requirement,
constraint, or correction:

1. Append an entry to `docs/decisions.md` (date, source, status, decision,
   impact, follow-up) in the same session.
2. Update `docs/overview.md` / `docs/architecture.md` if structure, tables,
   views, commands, or ports changed.
3. Update `docs/must-do.md` / `docs/must-not.md` if the working rules changed.
4. Mention the doc updates in your report.

Done only when `docs/must-do.md` "Definition of done" is fully satisfied.
