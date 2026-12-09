"""
Coffee Shop Sales Data Generator

Creates coffee_shop.duckdb populated with one full year of realistic
data for a small independent coffee shop.

Usage:
    pip install duckdb
    python generate_data.py
"""

import duckdb
import random
from datetime import datetime, timedelta, date

random.seed(42)

DB_PATH = "./db/coffee_shop.duckdb"

SCHEMA_SQL = """
CREATE TABLE products (
    product_id    INTEGER PRIMARY KEY,
    name          VARCHAR NOT NULL,
    category      VARCHAR NOT NULL
                  CHECK (category IN ('coffee','tea','cold_drink','pastry','sandwich','dessert')),
    price         DECIMAL(10,2) NOT NULL CHECK (price >= 0),
    cost          DECIMAL(10,2) NOT NULL CHECK (cost  >= 0),
    is_active     BOOLEAN DEFAULT TRUE,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE loyalty_members (
    member_id       INTEGER PRIMARY KEY,
    phone           VARCHAR NOT NULL UNIQUE,
    nickname        VARCHAR,
    loyalty_points  INTEGER NOT NULL DEFAULT 0,
    joined_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE employees (
    employee_id  INTEGER PRIMARY KEY,
    first_name   VARCHAR NOT NULL,
    role         VARCHAR NOT NULL
                 CHECK (role IN ('barista','cashier','shift_lead','owner')),
    hire_date    DATE NOT NULL
);

CREATE TABLE orders (
    order_id        BIGINT PRIMARY KEY,
    member_id       INTEGER,
    employee_id     INTEGER NOT NULL,
    order_datetime  TIMESTAMP NOT NULL,
    order_type      VARCHAR NOT NULL
                    CHECK (order_type IN ('dine_in','takeaway','delivery')),
    table_number    SMALLINT,
    status          VARCHAR NOT NULL DEFAULT 'completed'
                    CHECK (status IN ('completed','cancelled','refunded')),
    payment_method  VARCHAR
                    CHECK (payment_method IN ('cash','card','wallet') OR payment_method IS NULL),
    subtotal        DECIMAL(10,2) NOT NULL CHECK (subtotal >= 0),
    discount        DECIMAL(10,2) NOT NULL DEFAULT 0,
    tip             DECIMAL(10,2) NOT NULL DEFAULT 0,
    total           DECIMAL(10,2) NOT NULL CHECK (total    >= 0),
    FOREIGN KEY (member_id)   REFERENCES loyalty_members(member_id),
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
);

CREATE TABLE order_items (
    order_item_id  BIGINT PRIMARY KEY,
    order_id       BIGINT NOT NULL,
    product_id     INTEGER NOT NULL,
    quantity       INTEGER NOT NULL CHECK (quantity > 0),
    unit_price     DECIMAL(10,2) NOT NULL,
    line_total     DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id)   REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE INDEX idx_orders_datetime ON orders(order_datetime);
CREATE INDEX idx_orders_member   ON orders(member_id);
CREATE INDEX idx_items_order     ON order_items(order_id);
CREATE INDEX idx_items_product   ON order_items(product_id);
"""

# (id, name, category, price, cost) - prices in Toman
PRODUCTS = [
    (1,  "Espresso",          "coffee",      65000,  18000),
    (2,  "Americano",         "coffee",      85000,  22000),
    (3,  "Latte",             "coffee",     120000,  38000),
    (4,  "Cappuccino",        "coffee",     115000,  36000),
    (5,  "Flat White",        "coffee",     125000,  40000),
    (6,  "Mocha",             "coffee",     135000,  45000),
    (7,  "Macchiato",         "coffee",     110000,  34000),
    (8,  "Cortado",           "coffee",     100000,  30000),
    (9,  "Cold Brew",         "coffee",     130000,  35000),
    (10, "Iced Latte",        "coffee",     125000,  38000),
    (11, "Frappuccino",       "coffee",     150000,  50000),
    (12, "English Breakfast", "tea",         80000,  20000),
    (13, "Earl Grey",         "tea",         80000,  20000),
    (14, "Green Tea",         "tea",         75000,  18000),
    (15, "Chai Latte",        "tea",        110000,  30000),
    (16, "Matcha Latte",      "tea",        140000,  45000),
    (17, "Iced Tea",          "cold_drink",  90000,  22000),
    (18, "Lemonade",          "cold_drink",  85000,  20000),
    (19, "Smoothie",          "cold_drink", 130000,  40000),
    (20, "Croissant",         "pastry",      70000,  25000),
    (21, "Pain au Chocolat",  "pastry",      80000,  28000),
    (22, "Almond Croissant",  "pastry",      85000,  30000),
    (23, "Blueberry Muffin",  "pastry",      75000,  25000),
    (24, "Scone",             "pastry",      65000,  22000),
    (25, "Turkey Club",       "sandwich",   160000,  60000),
    (26, "Caprese",           "sandwich",   145000,  50000),
    (27, "Tuna Melt",         "sandwich",   150000,  55000),
    (28, "Cheesecake",        "dessert",    120000,  40000),
    (29, "Brownie",           "dessert",     90000,  30000),
    (30, "Tiramisu",          "dessert",    130000,  45000),
    (31, "Cookie",            "dessert",     50000,  15000),
    (32, "Seasonal Special",  "coffee",     140000,  45000),
]

# Popularity weights (Pareto-ish: a few hero drinks dominate)
PRODUCT_BASE_WEIGHTS = {
    1: 8,  2: 10, 3: 15, 4: 12, 5: 8,  6: 6,  7: 5,  8: 4,
    9: 7,  10: 10, 11: 6,
    12: 4, 13: 3, 14: 3, 15: 5, 16: 4,
    17: 4, 18: 3, 19: 3,
    20: 8, 21: 5, 22: 4, 23: 4, 24: 3,
    25: 3, 26: 2, 27: 2,
    28: 4, 29: 5, 30: 3, 31: 6, 32: 3,
}

COLD_DRINKS = {9, 10, 11, 17, 18, 19}
HOT_DRINKS  = {1, 2, 3, 4, 5, 6, 7, 8, 12, 13, 14, 15, 16}

EMPLOYEES = [
    (1, "Ali",     "barista",    date(2023, 3, 15)),
    (2, "Sara",    "barista",    date(2023, 6, 1)),
    (3, "Reza",    "cashier",    date(2023, 8, 20)),
    (4, "Maryam",  "shift_lead", date(2022, 11, 5)),
    (5, "Hossein", "barista",    date(2024, 1, 10)),
    (6, "Neda",    "cashier",    date(2024, 2, 14)),
    (7, "Amir",    "owner",      date(2022, 1, 1)),
    (8, "Fatemeh", "barista",    date(2024, 4, 1)),
]

NICKNAMES = [
    "Sara", "Ali", "Reza", "Neda", "Amir", "Mina", "Hassan", "Leila",
    "Omid", "Shiva", "Kaveh", "Bahar", "Arman", "Parisa", "Mehdi",
    "Nazanin", "Kamran", "Roya", "Hamid", "Sepideh", "Shirin", "Pouya",
]


def create_schema(con):
    for t in ("order_items", "orders", "loyalty_members", "employees", "products"):
        con.execute(f"DROP TABLE IF EXISTS {t}")
    for stmt in SCHEMA_SQL.split(";"):
        s = stmt.strip()
        if s:
            con.execute(s)


def seed_products(con):
    con.executemany(
        "INSERT INTO products (product_id, name, category, price, cost) "
        "VALUES (?, ?, ?, ?, ?)",
        PRODUCTS,
    )


def seed_employees(con):
    con.executemany(
        "INSERT INTO employees (employee_id, first_name, role, hire_date) "
        "VALUES (?, ?, ?, ?)",
        EMPLOYEES,
    )


def seed_members(con, n=300):
    rows = []
    for i in range(1, n + 1):
        phone = f"09{random.randint(100000000, 999999999):09d}"
        nickname = random.choice(NICKNAMES) if random.random() < 0.60 else None
        joined = datetime(2023, 1, 1) + timedelta(days=random.randint(0, 364))
        rows.append((i, phone, nickname, 0, joined))
    con.executemany(
        "INSERT INTO loyalty_members "
        "(member_id, phone, nickname, loyalty_points, joined_at) "
        "VALUES (?, ?, ?, ?, ?)",
        rows,
    )


def product_weight(product_id, month):
    base = PRODUCT_BASE_WEIGHTS[product_id]
    if product_id in COLD_DRINKS:
        if month in (6, 7, 8):
            return base * 2.0
        if month in (12, 1, 2):
            return base * 0.3
    if product_id in HOT_DRINKS:
        if month in (12, 1, 2):
            return base * 1.5
        if month in (6, 7, 8):
            return base * 0.7
    return base


def pick_product(month):
    ids = list(PRODUCT_BASE_WEIGHTS.keys())
    weights = [product_weight(pid, month) for pid in ids]
    return random.choices(ids, weights=weights, k=1)[0]


def seed_orders(con, start_date=date(2024, 1, 1), end_date=date(2024, 12, 31)):
    hours = list(range(7, 22))
    hour_weights = [4, 8, 9, 7, 5, 4, 3, 3, 2, 3, 4, 4, 3, 2, 1]

    # 0=Mon ... 6=Sun
    dow_weights = {0: 0.85, 1: 0.95, 2: 1.00, 3: 1.05, 4: 1.15, 5: 1.25, 6: 1.05}
    base_orders_per_day = 100

    item_count_weights = [0.50, 0.35, 0.12, 0.03]  # 1, 2, 3, 4 items

    product_prices = {p[0]: p[3] for p in PRODUCTS}
    barista_ids = [e[0] for e in EMPLOYEES if e[2] in ("barista", "cashier")]
    member_ids = list(range(1, 301))

    order_rows, item_rows = [], []
    order_id = 0
    order_item_id = 0

    current = start_date
    while current <= end_date:
        dow = current.weekday()
        month = current.month
        n_orders = max(30, int(random.gauss(base_orders_per_day * dow_weights[dow], 12)))

        for _ in range(n_orders):
            order_id += 1
            hour = random.choices(hours, weights=hour_weights, k=1)[0]
            ts = datetime.combine(current, datetime.min.time()) + timedelta(
                hours=hour,
                minutes=random.randint(0, 59),
                seconds=random.randint(0, 59),
            )

            order_type = random.choices(
                ["takeaway", "dine_in", "delivery"],
                weights=[0.55, 0.35, 0.10], k=1,
            )[0]
            table_number = random.randint(1, 12) if order_type == "dine_in" else None

            payment_method = random.choices(
                ["card", "cash", "wallet"],
                weights=[0.60, 0.25, 0.15], k=1,
            )[0]

            member_id = random.choice(member_ids) if random.random() < 0.25 else None
            employee_id = random.choice(barista_ids)

            status = random.choices(
                ["completed", "cancelled", "refunded"],
                weights=[0.97, 0.02, 0.01], k=1,
            )[0]

            n_items = random.choices([1, 2, 3, 4], weights=item_count_weights, k=1)[0]

            subtotal = 0.0
            order_items_buffer = []
            for _ in range(n_items):
                pid = pick_product(month)
                qty = random.choices([1, 2, 3], weights=[0.85, 0.13, 0.02], k=1)[0]
                unit_price = product_prices[pid]
                line_total = unit_price * qty
                subtotal += line_total
                order_item_id += 1
                order_items_buffer.append(
                    (order_item_id, order_id, pid, qty, unit_price, line_total)
                )

            discount = 0.0
            if member_id is not None and random.random() < 0.10:
                discount = round(subtotal * random.uniform(0.05, 0.15), 2)

            tip = 0.0
            if payment_method in ("card", "wallet") and random.random() < 0.40:
                tip = round((subtotal - discount) * random.uniform(0.05, 0.15), 2)
            elif payment_method == "cash" and random.random() < 0.15:
                base = subtotal - discount
                paid = ((int(base) // 5000) + 1) * 5000
                tip = float(paid) - base

            total = round(subtotal - discount + tip, 2)

            order_rows.append(
                (order_id, member_id, employee_id, ts, order_type, table_number,
                 status, payment_method, subtotal, discount, tip, total)
            )
            item_rows.extend(order_items_buffer)

        current += timedelta(days=1)

    print(f"  inserting {len(order_rows):,} orders and {len(item_rows):,} items ...")
    con.executemany(
        "INSERT INTO orders "
        "(order_id, member_id, employee_id, order_datetime, order_type, "
        " table_number, status, payment_method, subtotal, discount, tip, total) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        order_rows,
    )
    con.executemany(
        "INSERT INTO order_items "
        "(order_item_id, order_id, product_id, quantity, unit_price, line_total) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        item_rows,
    )


def update_loyalty_points(con):
    # 1 point per 10,000 Toman spent on completed orders
    con.execute("""
        UPDATE loyalty_members
        SET loyalty_points = COALESCE((
            SELECT CAST(SUM(o.total) / 10000 AS INTEGER)
            FROM orders o
            WHERE o.member_id = loyalty_members.member_id
              AND o.status = 'completed'
        ), 0)
    """)


def verify(con):
    print("\n=== Row counts ===")
    for t in ("products", "employees", "loyalty_members", "orders", "order_items"):
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:18s} {n:>8,}")

    print("\n=== Orders with/without loyalty member ===")
    row = con.execute("""
        SELECT
            SUM(CASE WHEN member_id IS NULL THEN 1 ELSE 0 END) AS walk_in,
            SUM(CASE WHEN member_id IS NOT NULL THEN 1 ELSE 0 END) AS member,
            COUNT(*) AS total
        FROM orders
    """).fetchone()
    print(f"  walk-in: {row[0]:,}  member: {row[1]:,}  total: {row[2]:,}")

    print("\n=== Top 5 products by revenue (completed) ===")
    for name, revenue in con.execute("""
        SELECT p.name, SUM(oi.line_total) AS revenue
        FROM order_items oi
        JOIN products p ON p.product_id = oi.product_id
        JOIN orders   o ON o.order_id  = oi.order_id
        WHERE o.status = 'completed'
        GROUP BY p.name
        ORDER BY revenue DESC
        LIMIT 5
    """).fetchall():
        print(f"  {name:20s} {revenue:>14,.0f}")

    print("\n=== Monthly revenue (completed) ===")
    for m, orders, revenue in con.execute("""
        SELECT strftime(order_datetime, '%Y-%m') AS month,
               COUNT(*)                          AS orders,
               ROUND(SUM(total), 0)              AS revenue
        FROM orders
        WHERE status = 'completed'
        GROUP BY month
        ORDER BY month
    """).fetchall():
        print(f"  {m}  orders={orders:>5}  revenue={revenue:>14,.0f}")


def main():
    con = duckdb.connect(DB_PATH)
    print(f"Building {DB_PATH} ...")
    create_schema(con)
    seed_products(con)
    seed_employees(con)
    seed_members(con)
    seed_orders(con)
    update_loyalty_points(con)
    verify(con)
    con.close()
    print(f"\nDone. Database file: {DB_PATH}")


if __name__ == "__main__":
    main()