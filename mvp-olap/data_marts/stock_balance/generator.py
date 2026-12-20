"""Generator for the independent stock_balance data mart.

Owns all physical tables in iceberg.stock_balance:
  stock_movements

Run: python generator.py
Requires: pyiceberg, pyarrow; REST catalog and S3 reachable.
"""

from __future__ import annotations

import os
import random
from datetime import datetime, timedelta

import pyarrow as pa
from pyiceberg.catalog import load_catalog

MART_SCHEMA = "stock_balance"
CATALOG_URI = os.getenv("ICEBERG_REST_URI", "http://localhost:8181")
S3_ENDPOINT = os.getenv("ICEBERG_S3_ENDPOINT", "http://localhost:9000")
S3_KEY = os.getenv("ICEBERG_S3_ACCESS_KEY", "admin")
S3_SECRET = os.getenv("ICEBERG_S3_SECRET_KEY", "password")
S3_REGION = os.getenv("ICEBERG_S3_REGION", "us-east-1")
WAREHOUSE = os.getenv("ICEBERG_WAREHOUSE", "s3://warehouse/")

N_ITEMS = 100
N_PURCHASES = 1000
MAX_LINES = 3
REVERSAL_RATIO = 0.05
SEED = 42


def f(name: str, typ, nullable: bool = True) -> pa.Field:
    return pa.field(name, typ, nullable=nullable)


pa_stock_movements = pa.schema([
    f("id", pa.int64()),
    f("item_id", pa.int64()),
    f("type", pa.string()),
    f("quantity", pa.float64()),
    f("reference_id", pa.int64()),
    f("created_at", pa.string()),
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

    start = datetime(2023, 1, 1)
    rows: list[dict] = []
    movement_id = 1
    pending_reversals: list[tuple[int, dict]] = []

    for purchase_id in range(1, N_PURCHASES + 1):
        purchased_at = start + timedelta(
            days=random.randint(0, 729),
            hours=random.randint(8, 20),
            minutes=random.randint(0, 59),
        )
        for _ in range(random.randint(1, MAX_LINES)):
            item_id = random.randint(1, N_ITEMS)
            qty = round(random.uniform(0.5, 30), 2)
            ts = purchased_at.strftime("%Y-%m-%d %H:%M:%S")
            movement = {
                "id": movement_id,
                "item_id": item_id,
                "type": "purchase",
                "quantity": qty,
                "reference_id": purchase_id,
                "created_at": ts,
            }
            rows.append(movement)
            movement_id += 1
            if random.random() < REVERSAL_RATIO:
                pending_reversals.append((purchase_id, movement))

    for purchase_id, movement in pending_reversals:
        base = datetime.strptime(movement["created_at"], "%Y-%m-%d %H:%M:%S")
        deleted_at = base + timedelta(hours=random.randint(1, 72))
        rows.append({
            "id": movement_id,
            "item_id": movement["item_id"],
            "type": "reversal",
            "quantity": -movement["quantity"],
            "reference_id": purchase_id,
            "created_at": deleted_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
        movement_id += 1

    write_table(catalog, "stock_movements", pa_stock_movements, rows)
    print(f"Done. Tables in iceberg.{MART_SCHEMA}")


if __name__ == "__main__":
    main()
