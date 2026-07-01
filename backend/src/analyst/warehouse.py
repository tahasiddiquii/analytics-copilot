"""The DuckDB warehouse — built in-process and seeded deterministically.

No external database: the star schema is created and filled with a fixed synthetic dataset (seeded
RNG) at startup, so every query returns stable results and the eval is reproducible. Execution is
read-only by construction: the SQL validator only ever clears SELECT statements, and results are
capped.
"""

from __future__ import annotations

import datetime as dt

import duckdb
import numpy as np

from analyst.schemas import QueryResult

_COUNTRIES = ["United States", "United Kingdom", "Germany", "India", "Canada", "Australia", "France", "Brazil"]
_PLANS = ["free", "pro", "enterprise"]
_CATEGORIES = ["Widgets", "Gadgets", "Analytics", "Storage", "Security"]
_STATUSES = ["completed", "pending", "cancelled"]


def _date(rng: np.random.Generator, start: dt.date, days: int) -> dt.date:
    return start + dt.timedelta(days=int(rng.integers(0, days)))


def build_warehouse() -> duckdb.DuckDBPyConnection:
    rng = np.random.default_rng(42)
    con = duckdb.connect(":memory:")
    con.execute("CREATE TABLE customers(customer_id INTEGER, name VARCHAR, country VARCHAR, plan VARCHAR, signup_date DATE)")
    con.execute("CREATE TABLE products(product_id INTEGER, name VARCHAR, category VARCHAR, price DECIMAL(10,2))")
    con.execute("CREATE TABLE orders(order_id INTEGER, customer_id INTEGER, order_date DATE, status VARCHAR)")
    con.execute("CREATE TABLE order_items(order_id INTEGER, product_id INTEGER, quantity INTEGER, unit_price DECIMAL(10,2))")

    customers = [
        (i, f"Customer {i}", _COUNTRIES[int(rng.integers(0, len(_COUNTRIES)))],
         str(rng.choice(_PLANS, p=[0.5, 0.35, 0.15])), _date(rng, dt.date(2024, 1, 1), 730))
        for i in range(1, 201)
    ]
    con.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", customers)

    products = [
        (i, f"Product {i}", _CATEGORIES[int(rng.integers(0, len(_CATEGORIES)))], round(float(rng.uniform(10, 500)), 2))
        for i in range(1, 41)
    ]
    con.executemany("INSERT INTO products VALUES (?,?,?,?)", products)
    price = {p[0]: p[3] for p in products}

    orders = []
    items = []
    for oid in range(1, 1501):
        cust = int(rng.integers(1, 201))
        orders.append((oid, cust, _date(rng, dt.date(2025, 1, 1), 365), str(rng.choice(_STATUSES, p=[0.8, 0.1, 0.1]))))
        for _ in range(int(rng.integers(1, 5))):
            pid = int(rng.integers(1, 41))
            qty = int(rng.integers(1, 6))
            unit = round(price[pid] * float(rng.choice([1.0, 1.0, 0.9])), 2)  # occasional discount
            items.append((oid, pid, qty, unit))
    con.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
    con.executemany("INSERT INTO order_items VALUES (?,?,?,?)", items)
    return con


_WAREHOUSE: duckdb.DuckDBPyConnection | None = None


def get_warehouse() -> duckdb.DuckDBPyConnection:
    global _WAREHOUSE
    if _WAREHOUSE is None:
        _WAREHOUSE = build_warehouse()
    return _WAREHOUSE


def run_query(sql: str, row_cap: int, con: duckdb.DuckDBPyConnection | None = None) -> QueryResult:
    con = con or get_warehouse()
    cur = con.cursor()  # isolated cursor per query
    cur.execute(sql)
    columns = [d[0] for d in cur.description]
    fetched = cur.fetchmany(row_cap + 1)
    truncated = len(fetched) > row_cap
    rows = [[_scalar(v) for v in row] for row in fetched[:row_cap]]
    return QueryResult(columns=columns, rows=rows, row_count=len(rows), truncated=truncated)


def _scalar(v: object) -> object:
    from decimal import Decimal

    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, dt.date):
        return v.isoformat()
    return v
