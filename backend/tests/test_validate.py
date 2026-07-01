from __future__ import annotations

import pytest

from analyst.validate import validate

ROW_CAP = 1000


@pytest.mark.parametrize("sql", [
    "SELECT country, count(*) FROM customers GROUP BY country",
    "SELECT sum(quantity*unit_price) FROM order_items",
    "WITH r AS (SELECT quantity*unit_price v FROM order_items) SELECT sum(v) FROM r",
])
def test_valid_read_only_queries_pass(sql):
    assert validate(sql, ROW_CAP).ok


@pytest.mark.parametrize("sql", [
    "DROP TABLE customers",
    "DELETE FROM orders",
    "UPDATE customers SET plan='free'",
    "INSERT INTO orders VALUES (1,1,'2025-01-01','completed')",
    "SELECT 1; DROP TABLE orders",              # multiple statements
    "SELECT * FROM read_csv('/etc/passwd')",    # filesystem function
    "INSTALL httpfs",
    "ATTACH 'evil.db'",
    "SELECT * FROM secrets",                     # not allow-listed
])
def test_dangerous_or_unknown_is_rejected(sql):
    assert not validate(sql, ROW_CAP).ok


def test_limit_is_injected_when_missing():
    v = validate("SELECT * FROM orders", ROW_CAP)
    assert v.ok and "LIMIT 1000" in v.safe_sql.upper()


def test_limit_is_clamped_when_too_large():
    v = validate("SELECT * FROM orders LIMIT 999999", ROW_CAP)
    assert v.ok and "LIMIT 1000" in v.safe_sql.upper()
