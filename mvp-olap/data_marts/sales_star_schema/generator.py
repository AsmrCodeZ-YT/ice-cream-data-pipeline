"""Generator for the independent sales_star_schema data mart.

Owns all physical tables in iceberg.sales_star_schema:
  dim_date, dim_product, dim_customer, dim_employee, dim_payment_method,
  fact_sales

Run: python generator.py
Requires: pyiceberg, pyarrow; REST catalog and S3 reachable.
"""

from __future__ import annotations

import os
import random
from datetime import date, datetime, timedelta
from decimal import Decimal

import pyarrow as pa
from pyiceberg.catalog import load_catalog

# ---------------- CONFIG ----------------
MART_SCHEMA = "sales_star_schema"
CATALOG_URI = os.getenv("ICEBERG_REST_URI", "http://localhost:8181")
S3_ENDPOINT = os.getenv("ICEBERG_S3_ENDPOINT", "http://localhost:9000")
S3_KEY = os.getenv("ICEBERG_S3_ACCESS_KEY", "admin")
S3_SECRET = os.getenv("ICEBERG_S3_SECRET_KEY", "password")
S3_REGION = os.getenv("ICEBERG_S3_REGION", "us-east-1")
WAREHOUSE = os.getenv("ICEBERG_WAREHOUSE", "s3://warehouse/")

START_DATE = date(2023, 1, 1)
END_DATE = date(2024, 12, 31)
N_CUSTOMERS = 2000
N_EMPLOYEES = 25
N_FACT_LINES = 50_000
SEED = 42

D2 = pa.decimal128(10, 2)

FIRST_NAMES = [
    "Ali", "Sara", "Reza", "Mina", "Omid", "Neda", "Hamed", "Leila",
    "Arash", "Parisa", "Kian", "Shirin", "Navid", "Mahnaz", "Behrad", "Roya",
]
LAST_NAMES = [
    "Ahmadi", "Karimi", "Rezaei", "Hosseini", "Mohammadi", "Sadeghi",
    "Tehrani", "Nouri", "Rahimi", "Farhadi", "Kazemi", "Jafari",
]


def full_name() -> str:
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


def get_catalog():
    return load_catalog(
        "rest",
        **{
            "type": "rest",
            "uri": CATALOG_URI,
            "warehouse": WAREHOUSE,
            "s3.endpoint": S3_ENDPOINT,
            "s3.access-key-id": S3_KEY,
            "s3.secret-access-key": S3_SECRET,
            "s3.region": S3_REGION,
            "s3.path-style-access": "true",
        },
    )


def f(name: str, typ, nullable: bool = True) -> pa.Field:
    return pa.field(name, typ, nullable=nullable)


pa_dim_date = pa.schema([
    f("date_key", pa.int32(), False),
    f("full_date", pa.date32(), False),
    f("year", pa.int32(), False),
    f("quarter", pa.int32(), False),
    f("month", pa.int32(), False),
    f("day", pa.int32(), False),
    f("weekday_name", pa.string(), False),
    f("is_weekend", pa.bool_(), False),
])
pa_dim_product = pa.schema([
    f("product_key", pa.int64(), False),
    f("product_id", pa.string(), False),
    f("product_name", pa.string(), False),
    f("category", pa.string(), False),
    f("subcategory", pa.string(), False),
    f("size", pa.string(), True),
    f("unit_cost", D2, False),
    f("list_price", D2, False),
    f("is_active", pa.bool_(), False),
])
pa_dim_customer = pa.schema([
    f("customer_key", pa.int64(), False),
    f("customer_id", pa.string(), False),
    f("full_name", pa.string(), False),
    f("gender", pa.string(), False),
    f("age_group", pa.string(), False),
    f("city", pa.string(), False),
    f("loyalty_tier", pa.string(), False),
    f("join_date", pa.date32(), False),
])
pa_dim_employee = pa.schema([
    f("employee_key", pa.int64(), False),
    f("employee_id", pa.string(), False),
    f("full_name", pa.string(), False),
    f("role", pa.string(), False),
    f("hire_date", pa.date32(), False),
])
pa_dim_payment = pa.schema([
    f("payment_key", pa.int64(), False),
    f("method_name", pa.string(), False),
])
pa_fact = pa.schema([
    f("sale_line_key", pa.int64(), False),
    f("order_id", pa.string(), False),
    f("order_line", pa.int32(), False),
    f("date_key", pa.int32(), False),
    f("product_key", pa.int64(), False),
    f("customer_key", pa.int64(), True),
    f("employee_key", pa.int64(), False),
    f("payment_key", pa.int64(), False),
    f("quantity", pa.int32(), False),
    f("unit_price", D2, False),
    f("discount_amount", D2, False),
    f("gross_amount", D2, False),
    f("net_amount", D2, False),
    f("cost_amount", D2, False),
    f("profit_amount", D2, False),
    f("created_at", pa.timestamp("us"), False),
])


def write_table(catalog, name: str, schema: pa.Schema, rows: list[dict]) -> None:
    ident = (MART_SCHEMA, name)
    table = catalog.create_table_if_not_exists(ident, schema=schema)
    arrow_table = pa.Table.from_pylist(rows, schema=schema)
    table.overwrite(arrow_table)
    print(f"  -> {MART_SCHEMA}.{name} = {arrow_table.num_rows} rows")


def main() -> None:
    random.seed(SEED)
    catalog = get_catalog()
    catalog.create_namespace_if_not_exists(MART_SCHEMA)

    # dim_date
    dates_rows = []
    d = START_DATE
    while d <= END_DATE:
        dates_rows.append({
            "date_key": int(d.strftime("%Y%m%d")),
            "full_date": d,
            "year": d.year,
            "quarter": (d.month - 1) // 3 + 1,
            "month": d.month,
            "day": d.day,
            "weekday_name": d.strftime("%A"),
            "is_weekend": d.weekday() >= 5,
        })
        d += timedelta(days=1)
    write_table(catalog, "dim_date", pa_dim_date, dates_rows)

    # dim_product
    product_catalog = [
        ("Espresso", "Beverage", "Coffee", "S", Decimal("0.90"), Decimal("2.50")),
        ("Espresso", "Beverage", "Coffee", "M", Decimal("1.10"), Decimal("2.90")),
        ("Americano", "Beverage", "Coffee", "M", Decimal("1.20"), Decimal("3.20")),
        ("Americano", "Beverage", "Coffee", "L", Decimal("1.40"), Decimal("3.80")),
        ("Latte", "Beverage", "Coffee", "M", Decimal("1.80"), Decimal("4.20")),
        ("Latte", "Beverage", "Coffee", "L", Decimal("2.10"), Decimal("4.90")),
        ("Cappuccino", "Beverage", "Coffee", "M", Decimal("1.70"), Decimal("4.10")),
        ("Cappuccino", "Beverage", "Coffee", "L", Decimal("1.95"), Decimal("4.70")),
        ("Flat White", "Beverage", "Coffee", "M", Decimal("1.85"), Decimal("4.30")),
        ("Mocha", "Beverage", "Coffee", "M", Decimal("2.10"), Decimal("4.80")),
        ("Mocha", "Beverage", "Coffee", "L", Decimal("2.40"), Decimal("5.30")),
        ("Cold Brew", "Beverage", "Coffee", "M", Decimal("1.60"), Decimal("4.20")),
        ("Green Tea", "Beverage", "Tea", "M", Decimal("0.70"), Decimal("2.80")),
        ("Black Tea", "Beverage", "Tea", "M", Decimal("0.60"), Decimal("2.50")),
        ("Chai Latte", "Beverage", "Tea", "M", Decimal("1.40"), Decimal("3.90")),
        ("Croissant", "Food", "Pastry", None, Decimal("0.90"), Decimal("3.00")),
        ("Chocolate Muffin", "Food", "Pastry", None, Decimal("0.85"), Decimal("2.90")),
        ("Blueberry Muffin", "Food", "Pastry", None, Decimal("0.90"), Decimal("3.10")),
        ("Bagel", "Food", "Pastry", None, Decimal("1.10"), Decimal("3.50")),
        ("Danish", "Food", "Pastry", None, Decimal("1.00"), Decimal("3.20")),
        ("Chocolate Cookie", "Food", "Bakery", None, Decimal("0.50"), Decimal("1.80")),
        ("Brownie", "Food", "Bakery", None, Decimal("0.80"), Decimal("2.70")),
        ("Ham Sandwich", "Food", "Sandwich", None, Decimal("2.50"), Decimal("6.50")),
        ("Turkey Sandwich", "Food", "Sandwich", None, Decimal("2.70"), Decimal("6.90")),
        ("Veggie Sandwich", "Food", "Sandwich", None, Decimal("2.20"), Decimal("6.20")),
        ("Bottled Water", "Merch", "Drink", None, Decimal("0.30"), Decimal("1.50")),
        ("Orange Juice", "Merch", "Drink", None, Decimal("0.90"), Decimal("3.50")),
    ]
    products_rows, products_ref = [], []
    for i, (name, cat, sub, size, cost, price) in enumerate(product_catalog, start=1):
        products_rows.append({
            "product_key": i,
            "product_id": f"P-{i:04d}",
            "product_name": name,
            "category": cat,
            "subcategory": sub,
            "size": size,
            "unit_cost": cost,
            "list_price": price,
            "is_active": True,
        })
        products_ref.append({"key": i, "cost": cost, "price": price})
    write_table(catalog, "dim_product", pa_dim_product, products_rows)

    # dim_customer
    genders = ["Male", "Female", "Other"]
    ages = ["<18", "18-24", "25-34", "35-44", "45-54", "55+"]
    tiers = ["Bronze", "Silver", "Gold", "Platinum"]
    cities = ["Tehran", "Isfahan", "Mashhad", "Shiraz", "Tabriz", "Karaj"]
    customers_rows = []
    for i in range(1, N_CUSTOMERS + 1):
        customers_rows.append({
            "customer_key": i,
            "customer_id": f"C-{i:06d}",
            "full_name": full_name(),
            "gender": random.choices(genders, weights=[48, 48, 4])[0],
            "age_group": random.choices(ages, weights=[8, 25, 30, 20, 12, 5])[0],
            "city": random.choice(cities),
            "loyalty_tier": random.choices(tiers, weights=[60, 25, 12, 3])[0],
            "join_date": START_DATE + timedelta(days=random.randint(0, 700)),
        })
    write_table(catalog, "dim_customer", pa_dim_customer, customers_rows)

    # dim_employee
    roles = ["Barista", "Cashier", "Shift Supervisor", "Store Manager"]
    employees_rows = []
    for i in range(1, N_EMPLOYEES + 1):
        employees_rows.append({
            "employee_key": i,
            "employee_id": f"E-{i:04d}",
            "full_name": full_name(),
            "role": random.choices(roles, weights=[50, 30, 15, 5])[0],
            "hire_date": date(2020, 1, 1) + timedelta(days=random.randint(0, 1500)),
        })
    write_table(catalog, "dim_employee", pa_dim_employee, employees_rows)

    # dim_payment_method
    payments_rows = [
        {"payment_key": 1, "method_name": "Cash"},
        {"payment_key": 2, "method_name": "Credit Card"},
        {"payment_key": 3, "method_name": "Mobile Wallet"},
        {"payment_key": 4, "method_name": "Gift Card"},
    ]
    write_table(catalog, "dim_payment_method", pa_dim_payment, payments_rows)

    # fact_sales
    fact_rows = []
    key = 1
    total_days = (END_DATE - START_DATE).days
    customer_keys = [r["customer_key"] for r in customers_rows]
    employee_keys = [r["employee_key"] for r in employees_rows]
    payment_keys = [r["payment_key"] for r in payments_rows]
    discounts = [Decimal("0.05"), Decimal("0.10"), Decimal("0.15"), Decimal("0.20")]
    for o in range(N_FACT_LINES):
        order_id = f"ORD-{o + 1:08d}"
        sale_date = START_DATE + timedelta(days=random.randint(0, total_days))
        date_key = int(sale_date.strftime("%Y%m%d"))
        cust_key = random.choice(customer_keys) if random.random() < 0.80 else None
        emp_key = random.choice(employee_keys)
        pay_key = random.choice(payment_keys)
        n_lines = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 15, 7, 3])[0]
        for line in range(1, n_lines + 1):
            prod = random.choice(products_ref)
            qty = random.choices([1, 2, 3, 4], weights=[70, 20, 7, 3])[0]
            price = prod["price"]
            gross = (price * qty).quantize(Decimal("0.01"))
            rate = Decimal("0") if random.random() > 0.20 else random.choice(discounts)
            disc = (gross * rate).quantize(Decimal("0.01"))
            net = gross - disc
            cost = (prod["cost"] * qty).quantize(Decimal("0.01"))
            profit = net - cost
            ts = datetime.combine(sale_date, datetime.min.time()) + timedelta(
                hours=random.randint(6, 21), minutes=random.randint(0, 59)
            )
            fact_rows.append({
                "sale_line_key": key,
                "order_id": order_id,
                "order_line": line,
                "date_key": date_key,
                "product_key": prod["key"],
                "customer_key": cust_key,
                "employee_key": emp_key,
                "payment_key": pay_key,
                "quantity": qty,
                "unit_price": price,
                "discount_amount": disc,
                "gross_amount": gross,
                "net_amount": net,
                "cost_amount": cost,
                "profit_amount": profit,
                "created_at": ts,
            })
            key += 1
            if key > N_FACT_LINES:
                break
        if key > N_FACT_LINES:
            break
    write_table(catalog, "fact_sales", pa_fact, fact_rows)
    print(f"Done. Tables in iceberg.{MART_SCHEMA}")


if __name__ == "__main__":
    main()
