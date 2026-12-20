"""Generator for the independent item_price_trend data mart.

Owns all physical tables in iceberg.item_price_trend:
  price_history

Run: python generator.py
Requires: pyiceberg, pyarrow; REST catalog and S3 reachable.
"""

from __future__ import annotations

import os
import random
from datetime import datetime, timedelta

import pyarrow as pa
from pyiceberg.catalog import load_catalog

MART_SCHEMA = "item_price_trend"
CATALOG_URI = os.getenv("ICEBERG_REST_URI", "http://localhost:8181")
S3_ENDPOINT = os.getenv("ICEBERG_S3_ENDPOINT", "http://localhost:9000")
S3_KEY = os.getenv("ICEBERG_S3_ACCESS_KEY", "admin")
S3_SECRET = os.getenv("ICEBERG_S3_SECRET_KEY", "password")
S3_REGION = os.getenv("ICEBERG_S3_REGION", "us-east-1")
WAREHOUSE = os.getenv("ICEBERG_WAREHOUSE", "s3://warehouse/")

N_ITEMS = 100
N_PRICE_RECORDS = 3000
SEED = 42


def f(name: str, typ, nullable: bool = True) -> pa.Field:
    return pa.field(name, typ, nullable=nullable)


pa_price_history = pa.schema([
    f("id", pa.int64()),
    f("item_id", pa.int64()),
    f("purchase_item_id", pa.int64()),
    f("price", pa.int64()),
    f("avg_cost_after", pa.float64()),
    f("recorded_at", pa.string()),
])


def get_catalog():
    return load_catalog("rest", **{
        "type": "rest",
        "uri": CATALOG_URI,
        "warehouse": WAREHOUSE,
        "s3.endpoint": S3_ENDPOINT,
        "s3.access-key-id": S3_KEY,
        "s3.secret-access-key": S3_SECRET,
        "s3.region": S3_REGION,
        "s3.path-style-access": "true",
    })


def write_table(catalog, name: str, schema: pa.Schema, rows: list[dict]) -> None:
    table = catalog.create_table_if_not_exists((MART_SCHEMA, name), schema=schema)
    arrow_table = pa.Table.from_pylist(rows, schema=schema)
    table.overwrite(arrow_table)
    print(f"  -> {MART_SCHEMA}.{name} = {arrow_table.num_rows} rows")


def main() -> None:
    random.seed(SEED)
    catalog = get_catalog()
    catalog.create_namespace_if_not_exists(MART_SCHEMA)

    base_prices = {
        item_id: random.randint(15_000, 1_500_000)
        for item_id in range(1, N_ITEMS + 1)
    }
    start = datetime(2023, 1, 1)
    rows = []
    for i in range(1, N_PRICE_RECORDS + 1):
        item_id = random.randint(1, N_ITEMS)
        recorded = start + timedelta(
            days=random.randint(0, 729),
            hours=random.randint(8, 20),
            minutes=random.randint(0, 59),
        )
        drift = 1 + random.uniform(-0.10, 0.15)
        price = max(1000, int(base_prices[item_id] * drift))
        rows.append({
            "id": i,
            "item_id": item_id,
            "purchase_item_id": i,
            "price": price,
            "avg_cost_after": float(price),
            "recorded_at": recorded.strftime("%Y-%m-%d %H:%M:%S"),
        })

    write_table(catalog, "price_history", pa_price_history, rows)
    print(f"Done. Tables in iceberg.{MART_SCHEMA}")


if __name__ == "__main__":
    main()
