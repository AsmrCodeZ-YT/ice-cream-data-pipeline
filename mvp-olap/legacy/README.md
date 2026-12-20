# Legacy Archive

These files are the superseded single-model / shared-schema assets. They are
kept read-only for reference and must not be executed, imported, or modified
by new work.

| Archived path | Original path | Why archived |
|---|---|---|
| `gen_BookOfSales.py` | `gen_BookOfSales.py` | Old shared `iceberg.shop_mart` star-schema generator; replaced by `data_marts/*/generator.py` |
| `gen-bookofsales.sql` | `gen-bookofsales.sql` | Old `iceberg.shop_mart` views; replaced by each mart's `mart.sql` |
| `deploy_views.sh` | `deploy_views.sh` | Old `iceberg.reporting` view deployer; replaced by optional `scripts/deploy_mart.sh` |
| `views/vw_sales_performance.sql` | `views/vw_sales_performance.sql` | Old reporting view with a missing `iceberg.mart.daily_sales` dependency; replaced by `data_marts/daily_sales/mart.sql` |
| `notebooks/datamart.ipynb` | `notebooks/datamart.ipynb` | Old `demo.shop` / `demo.mart` ledger+marts notebook; archived copy preserved here |

Notes:

- `notebooks/datamart.ipynb` at its original path is root-owned in this
  workspace and could not be unlinked by the local user; the archived copy in
  this directory is the preserved reference. Do not execute either copy (it
  contains a destructive drop helper).
- Existing live legacy namespaces (`iceberg.shop`, `iceberg.mart`,
  `iceberg.shop_mart`, `iceberg.reporting`) were left untouched. Dropping or
  purging them requires explicit approval of the exact statement and target.
- `coffee_shop_analytics.zip` is deliberately **not** part of this archive and
  must remain completely untouched: do not delete, modify, move, replace,
  unpack, or include it in any package.
- `sheama/BookSalesPannel.md` remains the domain reference and is not archived.
