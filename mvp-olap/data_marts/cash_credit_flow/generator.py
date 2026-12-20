"""Generator for the independent cash_credit_flow data mart.

Owns all physical tables in iceberg.cash_credit_flow:
  purchases

Run: python generator.py
Requires: pyiceberg, pyarrow; REST catalog and S3 reachable.
"""

from __future__ import annotations

import os
import random
from datetime import datetime, timedelta

import pyarrow as pa
from pyiceberg.catalog import load_catalog

MART_SCHEMA = "cash_credit_flow"
CATALOG_URI = os.getenv("ICEBERG_REST_URI", "http://localhost:8181")
S3_ENDPOINT = os.getenv("ICEBERG_S3_ENDPOINT", "http://localhost:9000")
S3_KEY = os.getenv("ICEBERG_S3_ACCESS_KEY", "admin")
S3_SECRET = os.getenv("ICEBERG_S3_SECRET_KEY", "password")
S3_REGION = os.getenv("ICEBERG_S3_REGION", "us-east-1")
WAREHOUSE = os.getenv("ICEBERG_WAREHOUSE", "s3://warehouse/")

NUM_PURCHASES = 1000
MAX_LINES = 5
DELETE_RATIO = 0.05
CREDIT_RATIO = 0.30
SEED = 42


def f(name: str, typ, nullable: bool = True) -> pa.Field:
    return pa.field(name, typ, nullable=nullable)


pa_purchases = pa.schema([
    f("id", pa.int64()),
    f("purchase_date", pa.string()),
    f("purchase_time", pa.string()),
    f("entered_at", pa.string()),
    f("total", pa.int64()),
    f("cash_amount", pa.int64()),
    f("credit_amount", pa.int64()),
    f("currency", pa.string()),
    f("status", pa.string()),
    f("deleted_at", pa.string(), True),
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
    end = datetime(2024, 12, 31)
    span = (end - start).days
    rows = []
    for p_id in range(1, NUM_PURCHASES + 1):
        p_date = start + timedelta(days=random.randint(0, span))
        h, m = random.randint(8, 20), random.randint(0, 59)
        entered = p_date + timedelta(hours=h, minutes=m + random.randint(0, 120))
        is_deleted = random.random() < DELETE_RATIO
        status = "deleted" if is_deleted else "active"
        deleted_at = entered.strftime("%Y-%m-%d %H:%M:%S") if is_deleted else None
        currency = random.choices(["toman", "usd", "eur"], weights=[0.92, 0.05, 0.03])[0]
        total = cash = credit = 0
        for _ in range(random.randint(1, MAX_LINES)):
            qty = round(random.uniform(0.5, 30), 2)
            unit_price = random.randint(1000, 1_500_000)
            line_total = int(qty * unit_price)
            payment_type = random.choices(
                ["cash", "credit"], weights=[1 - CREDIT_RATIO, CREDIT_RATIO]
            )[0]
            total += line_total
            if payment_type == "cash":
                cash += line_total
            else:
                credit += line_total
        rows.append({
            "id": p_id,
            "purchase_date": p_date.strftime("%Y-%m-%d"),
            "purchase_time": f"{h:02d}:{m:02d}",
            "entered_at": entered.strftime("%Y-%m-%d %H:%M:%S"),
            "total": total,
            "cash_amount": cash,
            "credit_amount": credit,
            "currency": currency,
            "status": status,
            "deleted_at": deleted_at,
        })

    write_table(catalog, "purchases", pa_purchases, rows)
    print(f"Done. Tables in iceberg.{MART_SCHEMA}")


if __name__ == "__main__":
    main()
