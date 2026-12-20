# Independent Data Marts

Each directory under `data_marts/` is one independent data mart package and
contains exactly four files:

```text
data_marts/<mart_slug>/
  generator.py   # synthetic data generation; owns iceberg.<mart_slug> tables
  schema.md      # complete schema documentation for this mart
  insights.md    # prioritized business insights (filled by insight agent later)
  mart.sql       # Trino analytical views for this mart only
```

Rules:

- One package = one independent data mart with its own `iceberg.<mart_slug>`
  schema and its own data.
- `generator.py` creates all physical tables and synthetic records needed by
  the mart through the Iceberg REST catalog. It must not read or write other
  marts.
- `mart.sql` contains `CREATE OR REPLACE VIEW` definitions and analytical
  queries for this mart only, fully qualified as `iceberg.<mart_slug>.<object>`.
  Trino must never create/modify physical tables or data.
- `insights.md` documents WHAT to analyze; `mart.sql` implements HOW through
  views. These are separate responsibilities.
- `schema.md` documents the actual tables, columns, types, nullability, logical
  keys/relationships, grain, rules, and generator parameters.
- Stage separation: `insights.md` is WHAT to analyze (future Business Insight
  Discovery agent); `mart.sql` is HOW through Trino views. The future
  dashboard-generation agent only converts existing insights and views into
  Superset datasets, charts, dashboards, and a dashboard ZIP; it must not
  invent insights/KPIs or write analytical SQL.
- Superset dashboard assets (and their ZIP) are separate deliverables and are
  not part of this four-file core package.
- `coffee_shop_analytics.zip` must remain completely untouched: never delete,
  modify, move, replace, unpack, or include it in any package.
- Legacy assets are archived under `legacy/`; do not execute them or connect
  new marts to legacy schemas (`shop`, `mart`, `shop_mart`, `reporting`).

Template: `docs/templates/insights.md`.

Optional convenience: `scripts/deploy_mart.sh` validates the package, runs
`generator.py`, applies `mart.sql` through Trino, and lists the resulting
objects. The four core files also work independently without any helper
script.

Commands (run from `mvp-olap/`):

```bash
# validate one package or all packages
python3 scripts/validate_mart.py <mart_slug>
python3 scripts/validate_mart.py --all

# optional convenience: validate, generate, apply mart.sql via Trino, verify
PYTHON_BIN=python3 ./scripts/deploy_mart.sh <mart_slug>

# package exactly the four core files into dist/marts/<mart_slug>.zip
./scripts/package_mart.sh <mart_slug>
```
