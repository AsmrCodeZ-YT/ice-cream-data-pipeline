import zipfile, pathlib

files = {
    "metadata.yaml": """version: 1.0.0
type: assets
""",
    "databases/coffee_shop_trino.yaml": """database_name: Coffee Shop Mart (Trino)
sqlalchemy_uri: trino://trino@trino:8080/iceberg/shop_mart
uuid: a1111111-1111-1111-1111-111111111111
version: 1.0.0
""",
    "datasets/v_product_performance.yaml": """table_name: v_product_performance
database_uuid: a1111111-1111-1111-1111-111111111111
uuid: b2222222-2222-2222-2222-222222222222
version: 1.0.0
schema: shop_mart
columns: []
metrics: []
""",
    "charts/revenue_by_product.yaml": """slice_name: Revenue by Product
viz_type: echarts_timeseries_bar
dataset_uuid: b2222222-2222-2222-2222-222222222222
uuid: c3333333-3333-3333-3333-333333333333
version: 1.0.0
params:
  viz_type: echarts_timeseries_bar
  x_axis: product_name
  metrics:
    - aggregate: SUM
      column:
        column_name: revenue
      label: Revenue
  groupby: []
  time_range: "No filter"
  row_limit: 20
  orientation: vertical
  x_axis_sort: Revenue
  x_axis_sort_asc: false
  color_scheme: supersetColors
  rich_tooltip: true
  show_legend: false
""",
    "charts/revenue_share_by_category.yaml": """slice_name: Revenue Share by Category
viz_type: pie
dataset_uuid: b2222222-2222-2222-2222-222222222222
uuid: d4444444-4444-4444-4444-444444444444
version: 1.0.0
params:
  viz_type: pie
  groupby:
    - category
  metric:
    aggregate: SUM
    column:
      column_name: revenue
    label: Revenue
  time_range: "No filter"
  row_limit: 10
  color_scheme: supersetColors
  show_legend: true
  show_labels: true
""",
    "charts/product_performance_table.yaml": """slice_name: Product Performance Table
viz_type: table
dataset_uuid: b2222222-2222-2222-2222-222222222222
uuid: e5555555-5555-5555-5555-555555555555
version: 1.0.0
params:
  viz_type: table
  all_columns:
    - product_name
    - category
    - units_sold
    - revenue
    - profit
  order_by_cols:
    - '["revenue", false]'
  row_limit: 50
  page_length: 20
  include_search: true
  show_cell_bars: true
  color_pn: true
""",
    "dashboards/coffee_shop_product_dashboard.yaml": """dashboard_title: Coffee Shop — Product Performance
uuid: f6666666-6666-6666-6666-666666666666
version: 1.0.0
metadata: {}
position:
  DASHBOARD_VERSION_KEY: v2
  GRID_ID:
    children:
      - ROW-1
      - ROW-2
    id: GRID_ID
    type: GRID
  HEADER_ID:
    id: HEADER_ID
    type: HEADER
  ROOT_ID:
    children:
      - GRID_ID
    id: ROOT_ID
    type: ROOT
  ROW-1:
    children:
      - CHART-1
      - CHART-2
    id: ROW-1
    meta:
      background: BACKGROUND_TRANSPARENT
    type: ROW
  ROW-2:
    children:
      - CHART-3
    id: ROW-2
    meta:
      background: BACKGROUND_TRANSPARENT
    type: ROW
  CHART-1:
    children: []
    id: CHART-1
    meta:
      chartId: 1
      height: 50
      sliceName: Revenue by Product
      uuid: c3333333-3333-3333-3333-333333333333
      width: 6
    type: CHART
  CHART-2:
    children: []
    id: CHART-2
    meta:
      chartId: 2
      height: 50
      sliceName: Revenue Share by Category
      uuid: d4444444-4444-4444-4444-444444444444
      width: 6
    type: CHART
  CHART-3:
    children: []
    id: CHART-3
    meta:
      chartId: 3
      height: 50
      sliceName: Product Performance Table
      uuid: e5555555-5555-5555-5555-555555555555
      width: 12
    type: CHART
""",
}

out = pathlib.Path("coffee_shop_analytics.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for path, content in files.items():
        z.writestr(path, content)
print(f"Created: {out.resolve()}")