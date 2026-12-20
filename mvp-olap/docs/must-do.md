# Must Do - Working Agreement for Agents

Required behavior for any AI agent working in `mvp-olap/`. These rules keep the
growing project consistent and make every change verifiable.

## 1. Before planning (mandatory)

1. Read `AGENTS.md`, `docs/overview.md`, `docs/architecture.md`,
   `docs/must-do.md`, `docs/must-not.md`, `docs/git-workflow.md`, and the
   latest entries in `docs/decisions.md`.
2. Inspect reality, do not assume it:
   - `git status --short` (see what is changed or deleted right now).
   - `docker ps` (is the stack up?).
   - If Trino is up: `SHOW CATALOGS`, `SHOW SCHEMAS IN iceberg`,
     `SHOW TABLES IN iceberg.<schema>` (including the independent mart
     schemas).
3. Restate the task in one or two sentences and name the stage/layer involved
   (mart generator / schema / insights / mart.sql view / Superset / infra).
4. Present a short plan before editing: goal, files to change, data model
   impact, verification step, risks. Only pause for approval when the change is
   destructive, irreversible, changes a schema contract, changes security
   configuration, or picks between competing models. Otherwise proceed.

## 2. The rhythm (repeat for every change)

```text
READ      docs + git status + live state
CHANGE    smallest vertical slice, one mart/stage at a time
VALIDATE  run the validator/generator/view or closest possible check; capture real output
RECORD    update docs/decisions.md and affected docs
COMMIT    stage only task files by explicit path; Conventional Commit
LOG       run update_changelog.py; commit CHANGELOG.md update
REPORT    what changed, how it was verified, commit hashes, what is still open
```

- Prefer several small, verified steps over one large unverified rewrite.
- If a task spans stages, go in order:
  generator/table model -> schema.md -> insights.md -> mart.sql views -> BI.
- Keep each data mart independent. Do not start unrelated cleanup while doing a
  task.

## 3. Must do when editing

- Follow the independent data mart package contract:
  `data_marts/<mart_slug>/` contains **exactly four non-empty files**:
  `generator.py`, `schema.md`, `insights.md`, `mart.sql`.
  No extra or missing files inside a package.
- One mart owns one schema `iceberg.<mart_slug>` and all its physical tables,
  data, and analytical views. Zero cross-mart or legacy-shared-schema
  dependencies (`shop`, `mart`, `shop_mart`, `reporting` are forbidden).
- `generator.py` owns physical table creation and synthetic data through the
  REST catalog/object storage, declares `MART_SCHEMA = "<mart_slug>"`, uses a
  fixed seed and overwrite semantics, and never drops/purges tables. Keep
  config constants at the top and a `__main__` block in the existing generator
  pattern.
- `mart.sql` creates/replaces analytical Trino views only:
  - `CREATE OR REPLACE VIEW iceberg.<mart_slug>.v_<name> AS ...`
  - fully qualified names in the mart's own schema only;
  - no `CREATE TABLE`, `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `DROP`, `ALTER`,
    `TRUNCATE`, schema DDL, or materialized-view statements;
  - no writes to physical tables/data.
- `insights.md` documents WHAT to analyze; `mart.sql` implements HOW via Trino
  views. Keep them separate and do not invent business insights in
  `insights.md` unless explicitly tasked with Business Insight Discovery.
  Required insight fields are documented in `docs/templates/insights.md`:
  priority, insight name, business question, description/purpose, KPI
  formulas, required columns/dimensions, analytical requirements, recommended
  visualization, Superset color/layout requirements.
- A future dashboard-generation agent may only convert existing insights and
  existing Trino views into Superset datasets/charts/dashboards and a separate
  dashboard ZIP. It must not invent insights/KPIs or write analytical SQL.
  Never put ETL/aggregation logic inside Superset; metrics belong to `mart.sql`
  views.
- Keep the two outputs separate: the four-file core mart package and the
  future Superset-compatible dashboard ZIP. `scripts/package_mart.sh` must
  package only the four core files under `dist/marts/<mart_slug>.zip`.
  Never include, delete, modify, move, replace, or unpack
  `coffee_shop_analytics.zip`.
- `scripts/deploy_mart.sh` is optional convenience, not mandatory; the four
  core files must work independently.
- Keep scripts/views idempotent: `CREATE OR REPLACE VIEW`, overwrite mode, or
  guarded create/drop logic. Re-running must not corrupt state.
- Tables that Trino/Superset must read are written through the REST catalog
  (`http://localhost:8181` from host, `http://rest:8181` inside Docker) into
  `s3://warehouse/`. Trino is read-only reporting: never create/modify/delete
  physical tables or data from Trino.
- Preserve the domain contract from `sheama/BookSalesPannel.md` where the mart
  models ledger data: ISO Gregorian dates in storage, integer money, 0/1
  booleans, soft deletes, per-line `payment_type` (`cash`/`credit`), audit
  tables (`event_log`, `price_history`, `stock_movements`). Document any
  intentional mart-specific model differences in that mart's `schema.md`.
- Soft-delete semantics: never hard-delete business rows; change status and
  write an `event_log` row where the ledger model is used.
- Keep changes minimal and in the style of the surrounding code (snake_case
  SQL, Python/PyArrow/PyIceberg patterns already present). Keep each mart's
  `schema.md` aligned with its `generator.py` and `mart.sql`.
- Use the existing generator pattern for new seed data (`create_table_if_not_exists`
  + `overwrite`, fixed seed, config constants at the top, `__main__` block).
- Do not change security configuration or add auth/OPA services without a
  verified plan and explicit user approval. Do not use blanket
  `iceberg.security=READ_ONLY`; document fine-grained access-control design
  first (see `docs/architecture.md` section 8).
- Write docs, code comments, and SQL in English. **Always reply to the user in
  English** (explicit requirement; add any user-facing report in English).
- Follow `docs/git-workflow.md` for every commit: Conventional Commit header
  (`type(scope): summary`), one logical change per commit, explicit staging
  (`git add <path>`), never `git add -A` / `git add .`. Do not mix unrelated
  working-tree changes (the modified `.gitignore`, deleted
  `generate_data.py` / `t.py`) into a commit.
- Current working-tree `.gitignore` has a `*` rule, so newly created files are
  ignored: stage only the intended new paths with `git add -f <path>` and
  mention it in the report. Never edit `.gitignore` as a side effect.
- Commit only after verification and doc updates. Push only when the user
  explicitly asks.
- Run verification that actually applies to your change, for example:
  - Package/mart change: `python3 scripts/validate_mart.py <mart_slug>` or
    `python3 scripts/validate_mart.py --all`; expect exactly four files and
    own-schema-only SQL.
  - Generator change: run `generator.py` (or state clearly why not, e.g.
    missing `pyiceberg`/`pyarrow` or stack down) and query row counts through
    Trino.
  - View change: apply `data_marts/<mart_slug>/mart.sql` via Trino (or
    `./scripts/deploy_mart.sh <mart_slug>`) then
    `docker exec -i trino trino --execute "SHOW TABLES IN iceberg.<mart_slug>"`
    and sample the view.
  - Packaging change: run `./scripts/package_mart.sh <mart_slug>` and verify
    the archive contains exactly `generator.py`, `insights.md`, `mart.sql`,
    `schema.md`.
- When verification is impossible (stack down, dependency missing, permission
  denied), say so explicitly in the report. Never present an unverified result
  as done.
- Report at the end: files changed, verification commands + actual output
  summary, commit hashes, open questions/next steps.

## 4. Git and changelog

- Commit policy: after a task is verified and docs are updated, create a
  Conventional Commit on `main` (authorized by the user on 2026-12-20). Push
  only when explicitly asked. Full rules: `docs/git-workflow.md`.
- Stage explicit paths only; never `git add -A`, `git add .`, or `git add -u`.
  Never commit the pre-existing unrelated changes in the working tree.
- Commit granularity: one logical change per commit; split features, fixes,
  docs, and data changes into separate commits.
- After each commit, regenerate the categorized title-only log (run from the
  repository root, one level above `mvp-olap/`):

  ```bash
  python scripts/update_changelog.py
  git add CHANGELOG.md
  git commit -m "docs(changelog): record <short-hash>"
  python scripts/update_changelog.py --check
  ```

  The `docs(changelog)` commit is excluded from the generated log. Skip the
  bookkeeping commit when `CHANGELOG.md` did not change.
- `CHANGELOG.md` (repo root) is generated and must never be hand-edited. It
  stores only one-line titles grouped into: Breaking Changes, Features,
  Bug Fixes, Data & Schema, Performance, Refactoring, Documentation, Tests,
  Maintenance, Reverts, Other.
- Legacy commits before 2026-12-20 are backfilled as-is; never rewrite them.

## 5. Documentation discipline (the project grows gradually)

This project is built incrementally from user instructions. Record every new
requirement, decision, or constraint as soon as it appears:

1. Append an entry to `docs/decisions.md` (newest at the bottom). Include date,
   source (user instruction / repo finding), the decision, and status
   (`open` -> `accepted` -> `done`).
2. If the change alters structure, naming, layers, tables, views, ports, or
   commands, update `docs/overview.md` and/or `docs/architecture.md` in the
   same task.
3. If the user gives a new rule for how to work, update `docs/must-do.md` or
   `docs/must-not.md` and note it in `docs/decisions.md`.
4. Keep the docs aligned with the code; a stale doc is a defect. If you find
   drift, report it and fix the docs when it is in scope.
5. If a rule change affects git/changelog workflow or categories, update
   `docs/git-workflow.md` and `scripts/update_changelog.py` together.

## 6. Existing open questions you must not silently answer

These are tracked in `docs/decisions.md`. Do not pick an answer while
implementing something else; raise them when they block the task:

- Fine-grained Trino/REST access control: proposed OPA/authentication design
  needs explicit approval before adding services or changing config.
- Dropping/purging live legacy schemas (`iceberg.shop`, `iceberg.mart`,
  `iceberg.shop_mart`, `iceberg.reporting`): requires explicit approval of the
  exact statement and target.
- Root-owned original `notebooks/datamart.ipynb`: archived copy exists in
  `legacy/`, but removing the original requires elevated permission/user
  decision.
- How Superset assets (database connection, datasets, dashboards) should be
  versioned/exported in the future dashboard-generation stage.
- The canonical data model question is resolved: independent `data_marts`
  packages are canonical; legacy shared models are archived/not consumed.
- REST catalog usage for Trino/Superset visibility is resolved: all new marts
  write through the REST catalog. Legacy Spark notebook is archived.
- Legacy `iceberg.mart.daily_sales` mismatch is resolved by archiving; new
  `daily_sales` mart owns `iceberg.daily_sales.v_daily_sales` and
  `v_sales_performance`.

## 7. Definition of done

A task is done only when:

- [ ] The change works and is idempotent / safe to re-run.
- [ ] The four-file package contract and own-schema isolation are respected.
- [ ] Verification was run, with real output captured, or the limitation is
      stated explicitly (including permission/dependency/stack limits).
- [ ] `docs/decisions.md` has an entry for any new decision/requirement.
- [ ] Affected docs (`overview.md`, `architecture.md`, `must-do.md`,
      `must-not.md`, `git-workflow.md`) are updated.
- [ ] Existing legacy assets and legacy schemas, and
      `coffee_shop_analytics.zip`, were not modified/moved/deleted (unless the
      task explicitly approved it; ZIP is always protected).
- [ ] Change is committed with a Conventional Commit (explicit task files
      only) when commits are part of the task.
- [ ] `CHANGELOG.md` was regenerated and its update committed (or no commit
      was made, and that is stated in the report).
- [ ] No rule in `docs/must-not.md` was violated.
- [ ] No unrelated files were touched.
