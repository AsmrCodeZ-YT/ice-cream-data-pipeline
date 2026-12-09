"""
Fake data loader for Coffee Shop purchase ledger into Iceberg.
Run: python generate_fake_data.py
"""
import inspect
import random
from datetime import date, datetime, timedelta
from decimal import Decimal

import pyarrow as pa
from faker import Faker
from pyiceberg.catalog import load_catalog
from pyiceberg.schema import Schema
from pyiceberg.types import (
    NestedField, StringType, IntegerType, LongType, DecimalType,
    DateType, TimestampType, BooleanType,
)

# ---------------- CONFIG ----------------
NAMESPACE     = "shop_mart"
CATALOG_URI   = "http://localhost:8181"
S3_ENDPOINT   = "http://localhost:9000"
S3_KEY        = "admin"
S3_SECRET     = "password"
S3_REGION     = "us-east-1"
WAREHOUSE     = "s3://warehouse/"

START_DATE   = date(2023, 1, 1)
END_DATE     = date(2024, 12, 31)
N_CUSTOMERS  = 2000
N_EMPLOYEES  = 25
N_FACT_LINES = 50_000

random.seed(42)
Faker.seed(42)
fake = Faker()

D2 = DecimalType(10, 2)

# ---------------- CATALOG ----------------
catalog = load_catalog(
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

# ---------------- ICEBERG SCHEMAS ----------------
schema_dim_date = Schema(
    NestedField(1, "date_key",     IntegerType(), required=True),
    NestedField(2, "full_date",    DateType(),    required=True),
    NestedField(3, "year",         IntegerType(), required=True),
    NestedField(4, "quarter",      IntegerType(), required=True),
    NestedField(5, "month",        IntegerType(), required=True),
    NestedField(6, "day",          IntegerType(), required=True),
    NestedField(7, "weekday_name", StringType(),  required=True),
    NestedField(8, "is_weekend",   BooleanType(), required=True),
)
schema_dim_product = Schema(
    NestedField(1, "product_key",  LongType(),    required=True),
    NestedField(2, "product_id",   StringType(),  required=True),
    NestedField(3, "product_name", StringType(),  required=True),
    NestedField(4, "category",     StringType(),  required=True),
    NestedField(5, "subcategory",  StringType(),  required=True),
    NestedField(6, "size",         StringType(),  required=False),
    NestedField(7, "unit_cost",    D2,            required=True),
    NestedField(8, "list_price",   D2,            required=True),
    NestedField(9, "is_active",    BooleanType(), required=True),
)
schema_dim_customer = Schema(
    NestedField(1, "customer_key", LongType(),   required=True),
    NestedField(2, "customer_id",  StringType(), required=True),
    NestedField(3, "full_name",    StringType(), required=True),
    NestedField(4, "gender",       StringType(), required=True),
    NestedField(5, "age_group",    StringType(), required=True),
    NestedField(6, "city",         StringType(), required=True),
    NestedField(7, "loyalty_tier", StringType(), required=True),
    NestedField(8, "join_date",    DateType(),   required=True),
)
schema_dim_employee = Schema(
    NestedField(1, "employee_key", LongType(),   required=True),
    NestedField(2, "employee_id",  StringType(), required=True),
    NestedField(3, "full_name",    StringType(), required=True),
    NestedField(4, "role",         StringType(), required=True),
    NestedField(5, "hire_date",    DateType(),   required=True),
)
schema_dim_payment = Schema(
    NestedField(1, "payment_key", LongType(),   required=True),
    NestedField(2, "method_name", StringType(), required=True),
)
schema_fact = Schema(
    NestedField(1,  "sale_line_key",   LongType(),      required=True),
    NestedField(2,  "order_id",        StringType(),    required=True),
    NestedField(3,  "order_line",      IntegerType(),   required=True),
    NestedField(4,  "date_key",        IntegerType(),   required=True),
    NestedField(5,  "product_key",     LongType(),      required=True),
    NestedField(6,  "customer_key",    LongType(),      required=False),
    NestedField(7,  "employee_key",    LongType(),      required=True),
    NestedField(8,  "payment_key",     LongType(),      required=True),
    NestedField(9,  "quantity",        IntegerType(),   required=True),
    NestedField(10, "unit_price",      D2,              required=True),
    NestedField(11, "discount_amount", D2,              required=True),
    NestedField(12, "gross_amount",    D2,              required=True),
    NestedField(13, "net_amount",      D2,              required=True),
    NestedField(14, "cost_amount",     D2,              required=True),
    NestedField(15, "profit_amount",   D2,              required=True),
    NestedField(16, "created_at",      TimestampType(), required=True),
)

# ---------------- ARROW SCHEMAS ----------------
def req(name, type_):
    return pa.field(name, type_, nullable=False)

def opt(name, type_):
    return pa.field(name, type_, nullable=True)

pa_dim_date = pa.schema([
    req("date_key",     pa.int32()),
    req("full_date",    pa.date32()),
    req("year",         pa.int32()),
    req("quarter",      pa.int32()),
    req("month",        pa.int32()),
    req("day",          pa.int32()),
    req("weekday_name", pa.string()),
    req("is_weekend",   pa.bool_()),
])
pa_dim_product = pa.schema([
    req("product_key",  pa.int64()),
    req("product_id",   pa.string()),
    req("product_name", pa.string()),
    req("category",     pa.string()),
    req("subcategory",  pa.string()),
    opt("size",         pa.string()),
    req("unit_cost",    pa.decimal128(10, 2)),
    req("list_price",   pa.decimal128(10, 2)),
    req("is_active",    pa.bool_()),
])
pa_dim_customer = pa.schema([
    req("customer_key", pa.int64()),
    req("customer_id",  pa.string()),
    req("full_name",    pa.string()),
    req("gender",       pa.string()),
    req("age_group",    pa.string()),
    req("city",         pa.string()),
    req("loyalty_tier", pa.string()),
    req("join_date",    pa.date32()),
])
pa_dim_employee = pa.schema([
    req("employee_key", pa.int64()),
    req("employee_id",  pa.string()),
    req("full_name",    pa.string()),
    req("role",         pa.string()),
    req("hire_date",    pa.date32()),
])
pa_dim_payment = pa.schema([
    req("payment_key", pa.int64()),
    req("method_name", pa.string()),
])
pa_fact = pa.schema([
    req("sale_line_key", pa.int64()),
    req("order_id",      pa.string()),
    req("order_line",    pa.int32()),
    req("date_key",      pa.int32()),
    req("product_key",   pa.int64()),
    opt("customer_key",  pa.int64()),
    req("employee_key",  pa.int64()),
    req("payment_key",   pa.int64()),
    req("quantity",      pa.int32()),
    req("unit_price",      pa.decimal128(10, 2)),
    req("discount_amount", pa.decimal128(10, 2)),
    req("gross_amount",    pa.decimal128(10, 2)),
    req("net_amount",      pa.decimal128(10, 2)),
    req("cost_amount",     pa.decimal128(10, 2)),
    req("profit_amount",   pa.decimal128(10, 2)),
    req("created_at",      pa.timestamp("us")),
])

# ---------------- HELPERS ----------------
def _drop_table(ident):
    """
    Drops a table, working around API differences across pyiceberg versions.
    Uses 'purge=True' only if the signature supports it.
    """
    try:
        sig = inspect.signature(catalog.drop_table)
        supports_purge = "purge" in sig.parameters
    except (TypeError, ValueError):
        supports_purge = False

    if supports_purge:
        catalog.drop_table(ident, purge=True)
        return "purged"
    catalog.drop_table(ident)
    return "plain"


def reset_table(name, schema):
    """
    Always rebuild the table from scratch.
    Falls back from purge-drop -> plain drop -> truncate.
    """
    ident = (NAMESPACE, name)

    if catalog.table_exists(ident):
        try:
            mode = _drop_table(ident)
            print(f"  [drop-{mode}] {name}")
        except Exception as e1:
            print(f"  [warn] drop failed for {name}: {type(e1).__name__}: {e1}")
            tbl = catalog.load_table(ident)
            try:
                tbl.delete()
                print(f"  [truncated] {name}")
            except Exception as e2:
                print(f"  [error] truncate failed for {name}: {type(e2).__name__}: {e2}")
                raise
            return tbl

    return catalog.create_table(ident, schema=schema)


def load(tbl, arrow_tbl):
    tbl.append(arrow_tbl)
    print(f"  -> {tbl.name()} = {arrow_tbl.num_rows} rows")


# ---------------- CREATE NAMESPACE & TABLES ----------------
try:
    catalog.create_namespace(NAMESPACE)
except Exception:
    pass

tbl_date     = reset_table("dim_date",           schema_dim_date)
tbl_product  = reset_table("dim_product",        schema_dim_product)
tbl_customer = reset_table("dim_customer",       schema_dim_customer)
tbl_employee = reset_table("dim_employee",       schema_dim_employee)
tbl_payment  = reset_table("dim_payment_method", schema_dim_payment)
tbl_fact     = reset_table("fact_sales",         schema_fact)

# ---------------- DIM DATE ----------------
print("> dim_date ...")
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
load(tbl_date, pa.Table.from_pylist(dates_rows, schema=pa_dim_date))

# ---------------- DIM PRODUCT ----------------
print("> dim_product ...")
CATALOG = [
    ("Espresso",         "Beverage", "Coffee",   "S",  Decimal("0.90"), Decimal("2.50")),
    ("Espresso",         "Beverage", "Coffee",   "M",  Decimal("1.10"), Decimal("2.90")),
    ("Americano",        "Beverage", "Coffee",   "M",  Decimal("1.20"), Decimal("3.20")),
    ("Americano",        "Beverage", "Coffee",   "L",  Decimal("1.40"), Decimal("3.80")),
    ("Latte",            "Beverage", "Coffee",   "M",  Decimal("1.80"), Decimal("4.20")),
    ("Latte",            "Beverage", "Coffee",   "L",  Decimal("2.10"), Decimal("4.90")),
    ("Cappuccino",       "Beverage", "Coffee",   "M",  Decimal("1.70"), Decimal("4.10")),
    ("Cappuccino",       "Beverage", "Coffee",   "L",  Decimal("1.95"), Decimal("4.70")),
    ("Flat White",       "Beverage", "Coffee",   "M",  Decimal("1.85"), Decimal("4.30")),
    ("Mocha",            "Beverage", "Coffee",   "M",  Decimal("2.10"), Decimal("4.80")),
    ("Mocha",            "Beverage", "Coffee",   "L",  Decimal("2.40"), Decimal("5.30")),
    ("Cold Brew",        "Beverage", "Coffee",   "M",  Decimal("1.60"), Decimal("4.20")),
    ("Green Tea",        "Beverage", "Tea",      "M",  Decimal("0.70"), Decimal("2.80")),
    ("Black Tea",        "Beverage", "Tea",      "M",  Decimal("0.60"), Decimal("2.50")),
    ("Chai Latte",       "Beverage", "Tea",      "M",  Decimal("1.40"), Decimal("3.90")),
    ("Croissant",        "Food",     "Pastry",   None, Decimal("0.90"), Decimal("3.00")),
    ("Chocolate Muffin", "Food",     "Pastry",   None, Decimal("0.85"), Decimal("2.90")),
    ("Blueberry Muffin", "Food",     "Pastry",   None, Decimal("0.90"), Decimal("3.10")),
    ("Bagel",            "Food",     "Pastry",   None, Decimal("1.10"), Decimal("3.50")),
    ("Danish",           "Food",     "Pastry",   None, Decimal("1.00"), Decimal("3.20")),
    ("Chocolate Cookie", "Food",     "Bakery",   None, Decimal("0.50"), Decimal("1.80")),
    ("Brownie",          "Food",     "Bakery",   None, Decimal("0.80"), Decimal("2.70")),
    ("Ham Sandwich",     "Food",     "Sandwich", None, Decimal("2.50"), Decimal("6.50")),
    ("Turkey Sandwich",  "Food",     "Sandwich", None, Decimal("2.70"), Decimal("6.90")),
    ("Veggie Sandwich",  "Food",     "Sandwich", None, Decimal("2.20"), Decimal("6.20")),
    ("Bottled Water",    "Merch",    "Drink",    None, Decimal("0.30"), Decimal("1.50")),
    ("Orange Juice",     "Merch",    "Drink",    None, Decimal("0.90"), Decimal("3.50")),
]
products_rows = []
products_ref  = []
for i, (name, cat, sub, size, cost, price) in enumerate(CATALOG, start=1):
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
load(tbl_product, pa.Table.from_pylist(products_rows, schema=pa_dim_product))

# ---------------- DIM CUSTOMER ----------------
print("> dim_customer ...")
GENDERS = ["Male", "Female", "Other"]
AGES    = ["<18", "18-24", "25-34", "35-44", "45-54", "55+"]
TIERS   = ["Bronze", "Silver", "Gold", "Platinum"]
CITIES  = ["Tehran", "Isfahan", "Mashhad", "Shiraz", "Tabriz", "Karaj"]
customers_rows = []
for i in range(1, N_CUSTOMERS + 1):
    customers_rows.append({
        "customer_key": i,
        "customer_id": f"C-{i:06d}",
        "full_name": fake.name(),
        "gender": random.choices(GENDERS, weights=[48, 48, 4])[0],
        "age_group": random.choices(AGES, weights=[8, 25, 30, 20, 12, 5])[0],
        "city": random.choice(CITIES),
        "loyalty_tier": random.choices(TIERS, weights=[60, 25, 12, 3])[0],
        "join_date": START_DATE + timedelta(days=random.randint(0, 700)),
    })
load(tbl_customer, pa.Table.from_pylist(customers_rows, schema=pa_dim_customer))

# ---------------- DIM EMPLOYEE ----------------
print("> dim_employee ...")
ROLES = ["Barista", "Cashier", "Shift Supervisor", "Store Manager"]
employees_rows = []
for i in range(1, N_EMPLOYEES + 1):
    employees_rows.append({
        "employee_key": i,
        "employee_id": f"E-{i:04d}",
        "full_name": fake.name(),
        "role": random.choices(ROLES, weights=[50, 30, 15, 5])[0],
        "hire_date": date(2020, 1, 1) + timedelta(days=random.randint(0, 1500)),
    })
load(tbl_employee, pa.Table.from_pylist(employees_rows, schema=pa_dim_employee))

# ---------------- DIM PAYMENT ----------------
print("> dim_payment_method ...")
payments_rows = [
    {"payment_key": 1, "method_name": "Cash"},
    {"payment_key": 2, "method_name": "Credit Card"},
    {"payment_key": 3, "method_name": "Mobile Wallet"},
    {"payment_key": 4, "method_name": "Gift Card"},
]
load(tbl_payment, pa.Table.from_pylist(payments_rows, schema=pa_dim_payment))

# ---------------- FACT SALES ----------------
print(f"> fact_sales ({N_FACT_LINES} lines) ...")
fact_rows = []
key = 1
total_days = (END_DATE - START_DATE).days
customer_keys = [r["customer_key"] for r in customers_rows]
employee_keys = [r["employee_key"] for r in employees_rows]
payment_keys  = [r["payment_key"]  for r in payments_rows]
discounts     = [Decimal("0.05"), Decimal("0.10"), Decimal("0.15"), Decimal("0.20")]

n_orders = N_FACT_LINES // 3
for o in range(n_orders):
    order_id  = f"ORD-{o+1:08d}"
    sale_date = START_DATE + timedelta(days=random.randint(0, total_days))
    date_key  = int(sale_date.strftime("%Y%m%d"))
    cust_key  = random.choice(customer_keys) if random.random() < 0.80 else None
    emp_key   = random.choice(employee_keys)
    pay_key   = random.choice(payment_keys)
    n_lines   = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 15, 7, 3])[0]

    for line in range(1, n_lines + 1):
        prod   = random.choice(products_ref)
        qty    = random.choices([1, 2, 3, 4], weights=[70, 20, 7, 3])[0]
        price  = prod["price"]
        gross  = (price * qty).quantize(Decimal("0.01"))
        rate   = Decimal("0") if random.random() > 0.20 else random.choice(discounts)
        disc   = (gross * rate).quantize(Decimal("0.01"))
        net    = gross - disc
        cost   = (prod["cost"] * qty).quantize(Decimal("0.01"))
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

load(tbl_fact, pa.Table.from_pylist(fact_rows, schema=pa_fact))

print("\nDone. Tables in iceberg.shop_mart:")
print("  dim_date, dim_product, dim_customer, dim_employee, dim_payment_method, fact_sales")