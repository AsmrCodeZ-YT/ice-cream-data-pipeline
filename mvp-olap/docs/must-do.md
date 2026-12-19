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
     `SHOW TABLES IN iceberg.<schema>`.
3. Restate the task in one or two sentences and name the layer(s) involved
   (ledger / mart / reporting view / Superset / infra).
4. Present a short plan before editing: goal, files to change, data model
   impact, verification step, risks. Only pause for approval when the change is
   destructive, irreversible, changes a schema contract, or picks between
   competing models. Otherwise proceed.

## 2. The rhythm (repeat for every change)

```text
READ      docs + git status + live state
CHANGE    smallest vertical slice, one layer at a time
VALIDATE  run the thing or the closest possible check; capture real output
RECORD    update docs/decisions.md and affected docs
COMMIT    stage only task files by explicit path; Conventional Commit
LOG       run update_changelog.py; commit CHANGELOG.md update
REPORT    what changed, how it was verified, commit hashes, what is still open
```

- Prefer several small, verified steps over one large unverified rewrite.
- If a task spans layers, go in order: raw/ledger -> mart -> view -> BI.
- Do not start unrelated cleanup while doing a task.

## 3. Must do when editing

- Keep scripts idempotent: `CREATE OR REPLACE VIEW`, overwrite mode, or
  guarded create/drop logic. Re-running must not corrupt state.
- Use fully qualified object names (`iceberg.reporting.vw_x`,
  `iceberg.shop_mart.fact_sales`, etc.) in SQL that runs through Trino.
- Views go in `views/vw_<name>.sql`, `CREATE OR REPLACE VIEW`, and are then
  applied with `./deploy_views.sh`. The script picks up new `.sql` files
  automatically.
- Tables that Trino/Superset must read are written through the REST catalog
  (`http://localhost:8181` from host, `http://rest:8181` inside Docker) into
  `s3://warehouse/`.
- Preserve the domain contract from `sheama/BookSalesPannel.md`: ISO Gregorian
  dates in storage, integer money, 0/1 booleans, soft deletes, per-line
  `payment_type` (`cash`/`credit`), audit tables (`event_log`,
  `price_history`, `stock_movements`).
- Soft-delete semantics: never hard-delete business rows; change status and
  write an `event_log` row where the ledger model is used.
- Keep changes minimal and in the style of the surrounding code (snake_case
  SQL, Python/PySpark/Arrow patterns already present).
- Use the existing generator pattern for new seed data (`reset_table` /
  overwrite writes, fixed seed, config constants at the top, `__main__` block).
- Write docs, code comments, and commit messages in English.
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
  - SQL change: run the statement and show the result row count or sample.
  - View change: `./deploy_views.sh` then
    `docker exec -i trino trino --catalog iceberg --schema reporting --execute "SHOW TABLES"`.
  - Notebook change: make sure the affected cells still reference existing
    tables/columns; note that full run requires Jupyter on :8888.
  - Generator change: run it or state clearly that it was not run and why.
- When verification is impossible (stack down, dependency missing), say so
  explicitly in the report. Never present an unverified result as done.
- Report at the end: files changed, verification commands + actual output
  summary, open questions/next steps.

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

- Canonical data model: ledger (`shop.*` / `mart.*`) or star schema
  (`iceberg.shop_mart`).
- How Spark should write to the REST catalog so Trino sees the same tables.
- Where `iceberg.mart.daily_sales` should come from for
  `views/vw_sales_performance.sql`.
- How Superset assets (database connection, datasets, dashboards) should be
  versioned, if at all.

## 7. Definition of done

A task is done only when:

- [ ] The change works and is idempotent / safe to re-run.
- [ ] Verification was run, with real output captured, or the limitation is
      stated explicitly.
- [ ] `docs/decisions.md` has an entry for any new decision/requirement.
- [ ] Affected docs (`overview.md`, `architecture.md`, `must-do.md`,
      `must-not.md`, `git-workflow.md`) are updated.
- [ ] Change is committed with a Conventional Commit (explicit task files
      only) when commits are part of the task.
- [ ] `CHANGELOG.md` was regenerated and its update committed (or no commit
      was made, and that is stated in the report).
- [ ] No rule in `docs/must-not.md` was violated.
- [ ] No unrelated files were touched.
