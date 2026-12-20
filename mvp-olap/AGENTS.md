# Coffee Shop OLAP MVP - OpenCode Agent Guide

This folder (`mvp-olap/`) is the analytics (OLAP) part of a coffee-shop ledger
project. It is a local Docker lakehouse MVP organized as independent data
marts. This file is the operating contract for any AI agent (OpenCode) working
here.

All paths below are relative to `mvp-olap/`.

## Read this first (every task, before planning)

OpenCode auto-loads this `AGENTS.md`; `opencode.json` also injects the five
project docs on every session. Still, explicitly read them in this order
before producing a plan:

1. `docs/overview.md` - what the MVP does, current state, scope, glossary.
2. `docs/architecture.md` - services, catalogs, independent marts, legacy
   archive, security design, known gaps.
3. `docs/must-do.md` - required workflow, conventions, definition of done.
4. `docs/must-not.md` - hard prohibitions (never violate these).
5. `docs/git-workflow.md` - commit convention, staging rules, changelog
   categories and update rhythm.
6. Latest entries in `docs/decisions.md` - open questions and recorded
   requirements.

If anything is missing or contradicts the repo, say so before acting. Do not
assume a table, column, view, or running container exists; check.

## Rhythm for every task

```text
1. LOAD      the docs above (already in context)
2. INSPECT   git status --short ; docker ps ; if Trino is up, SHOW SCHEMAS /
             SHOW TABLES in iceberg and in data mart schemas
3. PLAN      goal, files, stage(s), data-model impact, verification, risks.
             Ask only for destructive / irreversible / security / model-choice
             decisions.
4. CHANGE    smallest vertical slice, in mart stage order:
             generator/table model -> schema.md -> insights.md -> mart.sql
             views -> Superset
5. VERIFY    run validator/generator/view or closest check; capture real output
6. RECORD    append new requirements/decisions to docs/decisions.md; update
             affected docs when structure/naming/commands change
7. COMMIT    stage only task files by explicit path; Conventional Commit
             (details in docs/git-workflow.md)
8. LOG       python ../scripts/update_changelog.py ; commit the updated
             CHANGELOG.md as "docs(changelog): record <short-hash>"
9. REPORT    files changed, verification evidence, commit hashes, open
             questions
```

Never present unverified work as done. If the stack is down, a dependency is
missing, or a permission is denied, state exactly what could not be checked.

## Non-negotiables (summary - full list in `docs/must-not.md`)

- Do not destroy data or volumes: no `docker compose down -v`, no volume
  removal, no DROP/PURGE on existing namespaces (including legacy schemas),
  do not execute archived notebook/drop-helper cells.
- Do not reset/restore/revert/rewrite git history; do not touch deleted files
  `generate_data.py` / `t.py` or the modified `.gitignore`. Commit only
  verified work using Conventional Commits and explicit staging (never
  `git add -A`); push only when asked. Update `CHANGELOG.md` via the script,
  never by hand (see `docs/git-workflow.md`).
- Do not edit legacy/reference files: `legacy/**`, `docker-compose copy.yml`,
  `../mvp-oltp/**`, `docker/**` upstream assets, or rename catalogs/ports
  others depend on (`iceberg` Trino catalog, ports 8080 Trino / 8081 Spark UI /
  8181 REST / 9000 S3 / 8088 Superset).
- Independent `data_marts/<mart_slug>/` packages are canonical. Each contains
  exactly four files: `generator.py`, `schema.md`, `insights.md`, `mart.sql`.
  One mart owns `iceberg.<mart_slug>` with zero cross-mart or legacy-schema
  dependencies.
- Do not write physical tables/data from Trino; Trino executes `mart.sql` to
  create/replace analytical views only. Generator writes physical tables
  through the REST catalog (`localhost:8181`, warehouse `s3://warehouse/`).
- `insights.md` is WHAT (future insight-discovery output); `mart.sql` is HOW.
  Do not invent business insights/KPIs; the future dashboard-generation agent
  only consumes existing insights/views and produces a separate Superset
  dashboard ZIP. It must not write analytical SQL.
- Never delete, modify, move, replace, unpack, or include
  `coffee_shop_analytics.zip` in any package or archive.
- Do not add services/ports/dependencies or change security/auth config
  without plan and approval. Do not use blanket `iceberg.security=READ_ONLY`;
  fine-grained access control is designed/documented but not applied.
- Do not pretend gaps are fixed. Legacy files are archived under `legacy/`
  (original root-owned notebook remains at its path due filesystem
  permission); legacy live schemas remain untouched and unused by new marts.

## Current focus (baseline: 2026-12-20)

- Eight independent data marts exist with exactly four files each and have
  been generated/deployed/queried live: `sales_star_schema`, `daily_sales`,
  `monthly_summary`, `item_performance`, `credit_aging`, `stock_balance`,
  `item_price_trend`, `cash_credit_flow`.
- Framework scripts added: `scripts/validate_mart.py`,
  `scripts/deploy_mart.sh` (optional convenience), `scripts/package_mart.sh`.
- Legacy model files moved/copied to `legacy/`; legacy live schemas
  (`iceberg.shop`, `mart`, `shop_mart`, `reporting`) remain untouched. See
  `docs/decisions.md`.
- `insights.md` contains templates only; actual insight discovery and
  Superset dashboard generation are deferred.
- Open items (details in `docs/decisions.md`):
  1. Fine-grained Trino/REST access control (OPA/auth design proposed, not
     applied; needs approval).
  2. Dropping/purging live legacy schemas requires explicit exact-statement
     approval.
  3. Root-owned original `notebooks/datamart.ipynb` cannot be unlinked by the
     local user; archived copy exists in `legacy/notebooks/`.
  4. Superset asset versioning/export in the future dashboard stage.

## Map of this part

| Path | What it is |
|---|---|
| `docker-compose.yml` | Active stack: Spark, Iceberg REST, RustFS, Trino, Superset (Postgres, Redis) |
| `data_marts/<mart_slug>/` | Independent four-file mart packages (8 present) |
| `data_marts/README.md` | Package layout, rules, commands |
| `data_marts/*/generator.py` | Per-mart physical tables + synthetic data via REST catalog |
| `data_marts/*/schema.md` | Per-mart schema documentation |
| `data_marts/*/insights.md` | Per-mart insight template (deferred stage) |
| `data_marts/*/mart.sql` | Per-mart Trino `CREATE OR REPLACE VIEW` definitions |
| `docs/templates/insights.md` | Required insight template fields |
| `scripts/validate_mart.py` | Validates four-file contract + own-schema isolation |
| `scripts/deploy_mart.sh` | Optional validate/generate/apply convenience |
| `scripts/package_mart.sh` | Packages four core files to `dist/marts/<slug>.zip` |
| `legacy/` | Archived old notebook/generators/views; read-only reference |
| `trino/catalog/iceberg.properties` | Trino Iceberg REST catalog (`iceberg`) |
| `sheama/BookSalesPannel.md` | Domain spec of the ledger tables (read-only reference) |
| `docker/` | Stock Superset Docker assets + local dev `.env` |
| `docs/` | Agent docs: overview, architecture, must-do, must-not, git-workflow, decisions |
| `docs/git-workflow.md` | Commit convention, staging rules, changelog categories and rhythm |
| `../CHANGELOG.md` | Generated categorized git history, one title line per commit |
| `../scripts/update_changelog.py` | Rebuilds `CHANGELOG.md` from `git log`; `--check` validates |

## Commands

Run from `mvp-olap/`. Check `docker ps` before assuming any of these can run.

```bash
# start the local stack
docker compose up -d

# check what is running
docker ps --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'

# validate one mart package or all packages (exactly four files, own schema)
python3 scripts/validate_mart.py <mart_slug>
python3 scripts/validate_mart.py --all

# optional convenience: validate -> generate -> apply mart.sql -> list objects
# (PYTHON_BIN must have pyiceberg and pyarrow; stack must be up)
PYTHON_BIN=python3 ./scripts/deploy_mart.sh <mart_slug>

# manual apply of a mart's views (uses container "trino")
docker exec -i trino trino --catalog iceberg --schema <mart_slug> \
  < data_marts/<mart_slug>/mart.sql

# package exactly the four core files into dist/marts/<mart_slug>.zip
./scripts/package_mart.sh <mart_slug>

# query Trino from the CLI
docker exec -i trino trino --execute \
  "SELECT * FROM iceberg.<mart_slug>.v_<name> LIMIT 5"

# rebuild CHANGELOG.md from git history after committing a change
python ../scripts/update_changelog.py

# verify CHANGELOG.md is current (exit 1 if not)
python ../scripts/update_changelog.py --check
```

UIs: Superset http://localhost:8088, Trino http://localhost:8080, Spark UI
http://localhost:8081, Jupyter http://localhost:8888, RustFS console
http://localhost:9001.

## Language

Write docs, code comments, SQL, and reports in English. Always reply to the
user in English (explicit requirement).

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
