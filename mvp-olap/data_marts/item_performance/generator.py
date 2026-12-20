"""Generator for the independent item_performance data mart.

Owns all physical tables in iceberg.item_performance:
  items, purchases, purchase_items

Run: python generator.py
Requires: pyiceberg, pyarrow; REST catalog and S3 reachable.
"""

from __future__ import annotations

import os
import random
from datetime import datetime, timedelta

import pyarrow as pa
from pyiceberg.catalog import load_catalog

MART_SCHEMA = "item_performance"
CATALOG_URI = os.getenv("ICEBERG_REST_URI", "http://localhost:8181")
S3_ENDPOINT = os.getenv("ICEBERG_S3_ENDPOINT", "http://localhost:9000")
S3_KEY = os.getenv("ICEBERG_S3_ACCESS_KEY", "admin")
S3_SECRET = os.getenv("ICEBERG_S3_SECRET_KEY", "password")
S3_REGION = os.getenv("ICEBERG_S3_REGION", "us-east-1")
WAREHOUSE = os.getenv("ICEBERG_WAREHOUSE", "s3://warehouse/")

NUM_ITEMS = 100
NUM_PURCHASES = 1000
MAX_LINES = 5
DELETE_RATIO = 0.05
INACTIVE_RATIO = 0.05
CREDIT_RATIO = 0.30
SEED = 42

UNITS = ["kg", "liter", "piece", "pack", "gram", "shot"]
ITEM_CATALOG = {
    "coffee": ["Espresso Beans", "Arabica Beans", "Robusta Beans", "Decaf Beans",
               "Ground Coffee", "Cold Brew Concentrate", "Instant Coffee"],
    "dairy": ["Whole Milk", "Low-fat Milk", "Oat Milk", "Almond Milk", "Soy Milk",
              "Heavy Cream", "Whipped Cream", "Butter"],
    "syrup": ["Vanilla Syrup", "Caramel Syrup", "Hazelnut Syrup", "Chocolate Syrup",
              "Strawberry Syrup", "Cinnamon Syrup", "Honey", "Maple Syrup"],
    "tea": ["Black Tea", "Green Tea", "Earl Grey", "Chamomile", "Peppermint",
            "Hibiscus", "Masala Chai"],
    "pastry": ["Croissant", "Chocolate Croissant", "Blueberry Muffin", "Cheesecake",
               "Brownie", "Cinnamon Roll", "Danish Pastry", "Macaron"],
    "sandwich": ["Turkey Sandwich", "Club Sandwich", "Veggie Wrap", "Tuna Sandwich",
                 "Grilled Cheese", "Bagel with Cream Cheese"],
    "cold_drink": ["Cola", "Sparkling Water", "Orange Juice", "Lemonade", "Iced Tea",
                   "Bottled Water"],
    "supplies": ["Paper Cup 8oz", "Paper Cup 12oz", "Paper Cup 16oz", "Lid 8oz",
                 "Lid 12oz", "Lid 16oz", "Napkin", "Straw", "Coffee Filter",
                 "Cleaning Tablet", "Takeaway Bag"],
}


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
pa_items = pa.schema([
    f("id", pa.int64()),
    f("name", pa.string()),
    f("unit", pa.string()),
    f("current_stock", pa.float64()),
    f("avg_cost", pa.float64()),
    f("last_price", pa.int64()),
    f("sale_price", pa.int64()),
    f("is_active", pa.int64()),
    f("created_at", pa.string()),
])
pa_purchase_items = pa.schema([
    f("id", pa.int64()),
    f("purchase_id", pa.int64()),
    f("item_id", pa.int64()),
    f("item_name", pa.string()),
    f("unit", pa.string()),
    f("quantity", pa.float64()),
    f("unit_price", pa.int64()),
    f("line_total", pa.int64()),
    f("payment_type", pa.string()),
    f("margin_pct", pa.float64(), True),
    f("sale_price_before", pa.int64()),
    f("sale_price_after", pa.int64(), True),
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


def build_items() -> list[dict]:
    flat = [(name, cat) for cat, names in ITEM_CATALOG.items() for name in names]
    items = []
    for i in range(1, NUM_ITEMS + 1):
        base_name, _ = flat[(i - 1) % len(flat)]
        name = base_name if i <= len(flat) else f"{base_name} {i // len(flat) + 1}"
        base = random.randint(15_000, 1_500_000)
        avg_cost = round(base * random.uniform(0.95, 1.05), 2)
        sale_price = int(avg_cost * random.uniform(1.15, 1.60))
        current_stock = round(random.uniform(0, 500), 2)
        created = datetime(2023, 1, 1) + timedelta(
            days=random.randint(0, 600),
            hours=random.randint(8, 18),
            minutes=random.randint(0, 59),
        )
        items.append({
            "id": i,
            "name": name,
            "unit": random.choice(UNITS),
            "current_stock": current_stock,
            "avg_cost": avg_cost,
            "last_price": int(avg_cost),
            "sale_price": sale_price,
            "is_active": 0 if random.random() < INACTIVE_RATIO else 1,
            "created_at": created.strftime("%Y-%m-%d %H:%M:%S"),
        })
    return items


def main() -> None:
    random.seed(SEED)
    catalog = get_catalog()
    catalog.create_namespace_if_not_exists(MART_SCHEMA)
    items = build_items()
    write_table(catalog, "items", pa_items, items)

    start = datetime(2023, 1, 1)
    end = datetime(2024, 12, 31)
    span = (end - start).days

    purchases_rows, pi_rows = [], []
    pi_id = 1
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
            item = items[random.randint(0, NUM_ITEMS - 1)]
            qty = round(random.uniform(0.5, 30), 2)
            unit_price = max(1000, int(item["avg_cost"] * random.uniform(0.90, 1.15)))
            line_total = int(qty * unit_price)
            payment_type = random.choices(
                ["cash", "credit"], weights=[1 - CREDIT_RATIO, CREDIT_RATIO]
            )[0]
            if random.random() < 0.6:
                margin_pct = round(random.uniform(5, 40), 1)
                sale_before = item["sale_price"]
                sale_after = int(sale_before * (1 + margin_pct / 100))
            else:
                margin_pct = None
                sale_before = item["sale_price"]
                sale_after = None
            pi_rows.append({
                "id": pi_id,
                "purchase_id": p_id,
                "item_id": item["id"],
                "item_name": item["name"],
                "unit": item["unit"],
                "quantity": qty,
                "unit_price": unit_price,
                "line_total": line_total,
                "payment_type": payment_type,
                "margin_pct": margin_pct,
                "sale_price_before": sale_before,
                "sale_price_after": sale_after,
            })
            pi_id += 1
            total += line_total
            if payment_type == "cash":
                cash += line_total
            else:
                credit += line_total
        purchases_rows.append({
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

    write_table(catalog, "purchases", pa_purchases, purchases_rows)
    write_table(catalog, "purchase_items", pa_purchase_items, pi_rows)
    print(f"Done. Tables in iceberg.{MART_SCHEMA}")


if __name__ == "__main__":
    main()
