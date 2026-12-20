# Must Not - Hard Prohibitions

These are hard rules for any AI agent working in `mvp-olap/`. Do not violate
them even if a shortcut looks convenient. If a task seems to require one of
them, stop and ask the user.

## 1. Git and repo safety

- Do NOT reset, checkout, restore, revert, amend, rebase, squash, force-push,
  or rewrite git history that already exists. Legacy commits stay as they are.
- Do NOT undo existing working-tree changes, including the modified
  `.gitignore` and the deleted files `mvp-olap/generate_data.py` and
  `mvp-olap/t.py`. If they matter, mention them and ask. Never edit
  `.gitignore` as a side effect; its current working-tree copy ends with `*`.
- Do NOT delete untracked artifacts (`coffee_shop_analytics.zip`,
  `notebooks/.ipynb_checkpoints/`, docs, etc.) unless explicitly asked. The
  `coffee_shop_analytics.zip` protection is absolute: never delete, modify,
  move, replace, unpack, or include it in any archive.
- Do NOT push to any remote unless the user explicitly asks. Commits are
  allowed only under `docs/git-workflow.md`: verified task, Conventional
  Commit, explicit staging, direct on `main`.
- Do NOT stage unrelated changes. Never run `git add -A`, `git add .`, or
  `git add -u`; stage explicit paths only. Never commit the modified
  `.gitignore` or the deleted `generate_data.py` / `t.py` unless the task is
  explicitly about them.
- Do NOT commit unverified or broken work, and do NOT create commit types or
  categories outside `docs/git-workflow.md` (update the doc, the script, and
  `docs/decisions.md` first).
- Do NOT hand-edit `CHANGELOG.md`; it is generated from `git log` by
  `scripts/update_changelog.py`. Never write narrative descriptions there.
- Do NOT skip the changelog update after a commit unless `CHANGELOG.md` did
  not change.
- Do NOT rename or move existing directories (including the misspelled
  `sheama/`) as a side effect of another task. The legacy archive move was an
  explicit user request; do not move or edit archived files further without a
  task about them.

## 2. Destructive data and Docker operations

- Do NOT run `docker compose down -v`, `docker volume rm`, `docker system
  prune`, or anything that removes the named volumes `superset_home`,
  `db_home`, `redis`. Superset metadata and caches live there.
- Do NOT run destructive DROP statements against the catalog: no
  `DROP TABLE`, `DROP VIEW`, `DROP NAMESPACE ... CASCADE`, no `PURGE` on
  existing namespaces (including legacy `shop`, `mart`, `shop_mart`,
  `reporting`), unless the user explicitly approves the exact statement and
  target.
- Do NOT execute the archived notebook
  (`legacy/notebooks/datamart.ipynb` or the root-owned original
  `notebooks/datamart.ipynb`) or any `RESET = True`/drop helper path in any
  generator without explicit approval. These drop existing data.
- Do NOT point destructive commands at anything other than the local Docker
  stack defined in `docker-compose.yml`.
- Do NOT overwrite `./warehouse`, `./db`, or `db/coffee_shop.duckdb` contents
  outside the documented generators.

## 3. Files that are reference or legacy - do not edit

- `legacy/**` - archived old notebook/generators/views. Read-only reference;
  never execute, edit, or reconnect new marts to its schemas.
- `docker-compose copy.yml` - stale duplicate; ignore it, do not "fix" it.
- `../mvp-oltp/**` - the operational panel prototype, outside this part. Read
  for domain context only.
- `docker/**` - stock Apache Superset docker assets (including `docker/.env`).
  Do not reformat or "modernize" them; do not change credentials or secret
  keys. (Adding a clearly isolated local override is allowed only when the
  task requires it.)
- `trino/catalog/iceberg.properties` catalog name and connection details -
  depended on by all mart views (`iceberg.*`), `scripts/deploy_mart.sh`, and
  Superset. Do not rename the catalog or change ports/endpoints without
  checking all consumers.
- `docker-compose.yml` port mappings that other parts depend on: Trino
  `8080:8080`, Spark UI `8081:8080`, REST `8181:8181`, object store
  `9000:9000`, Superset `8088:8088`. Do not move them casually.
- `sheama/BookSalesPannel.md` - the domain specification. Read-only reference;
  do not rewrite it to match code. If code disagrees, raise the discrepancy.

## 4. Data model, packages, and SQL

- Do NOT invent a new shared data model or reuse legacy shared namespaces.
  Independent `data_marts/<mart_slug>` packages owning
  `iceberg.<mart_slug>` are canonical. Legacy shared models
  (`demo.shop`/`demo.mart` and `iceberg.shop_mart`) are archived and must not
  be consumed by new marts.
- Do NOT allow a mart package to contain fewer or more than exactly four
  non-empty files: `generator.py`, `schema.md`, `insights.md`, `mart.sql`.
- Do NOT reference another mart or legacy schema from a mart's
  `generator.py`, `mart.sql`, or `schema.md`; only `iceberg.<mart_slug>.*` is
  allowed.
- Do NOT let Trino create/modify/delete physical tables or data in a mart
  schema. `mart.sql` is limited to `CREATE OR REPLACE VIEW` analytical views;
  no `CREATE TABLE`, DML, DROP, ALTER, TRUNCATE, schema DDL, or materialized
  views.
- Do NOT change a table schema, column name, type, or semantics as a hidden
  side effect of another task. Propose it and get agreement; update that
  mart's `schema.md` and `insights.md` references accordingly.
- Do NOT invent business insights, KPIs, or analytical SQL inside Superset or
  inside the future dashboard-generation agent. `insights.md` is WHAT;
  `mart.sql` is HOW; dashboard generation only consumes existing insights and
  views. Do NOT put ETL/aggregation logic inside Superset.
- Do NOT mix the four-file core mart package with future Superset dashboard
  assets/ZIP. `scripts/package_mart.sh` packages only the four core files;
  `coffee_shop_analytics.zip` is never included or touched.
- Do NOT use `CREATE TABLE` / `CREATE VIEW` without `IF NOT EXISTS` or
  `OR REPLACE` in deployable SQL; it must be re-runnable.
- Do NOT use unqualified table names or uppercase identifiers in Trino SQL.
- Do NOT claim a table/column/view exists without checking the actual schema
  or the defining file.
- Do NOT store dates as Jalali in data, store money as floats in new ledger
  columns, or represent booleans as text. (Existing `avg_cost REAL` is
  intentional per spec; star-schema decimal/boolean choices are documented in
  its own `schema.md`; do not alter them unilaterally.)
- Do NOT change fixture parameters to make a query return nicer-looking data
  unless the task is about fixtures. Changes to seed, counts, and ratios must
  be reported.
- Do NOT use blanket `iceberg.security=READ_ONLY` or change Trino/REST
  security, auth, or access-control configuration without a verified
  fine-grained design and explicit approval. Current auth/OPA configuration is
  documented as proposed, not applied.

## 5. Architecture and dependencies

- Do NOT add new services, images, ports, or heavyweight Python dependencies
  to the stack without an explicit plan and user approval.
- Do NOT bypass the Iceberg REST catalog for data that Trino/Superset must
  read (for example writing only to a local Hadoop warehouse).
- Do NOT introduce production secrets, real credentials, or personal data.
  The `admin`/`password` values are local-dev only; do not copy them into new
  contexts or logs.
- Do NOT enable/disable Superset auth or change its database/config in ways
  that break the documented local setup unless asked.
- Do NOT run long-running or interactive commands that can hang an agent
  session (unbounded waits, container shells, `docker compose logs -f`, etc.).

## 6. Behavior toward the user and the repo

- Do NOT perform broad refactors, mass reformatting, or "while I was here"
  edits outside the requested scope.
- Do NOT present unverified work as complete. If you could not run/verify
  something, say exactly what was not checked and why.
- Do NOT invent results, row counts, or command outputs.
- Do NOT ignore updated instructions in `AGENTS.md`, `docs/`, or
  `docs/decisions.md`; if two rules conflict, stop and ask.
- Do NOT ask unnecessary clarification questions before trivial reversible
  steps; do ask when the action is destructive, irreversible, changes
  security config, or chooses between the open decisions listed in
  `must-do.md`.
- Do NOT reply in a language other than English; replies to the user must be
  in English.
