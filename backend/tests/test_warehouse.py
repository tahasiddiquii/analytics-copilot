from __future__ import annotations

from analyst.schema_link import link_tables
from analyst.warehouse import run_query


def test_query_returns_rows():
    result = run_query("SELECT count(*) FROM products", 10)
    assert result.rows[0][0] == 40  # seeded product count


def test_row_cap_truncates():
    result = run_query("SELECT * FROM order_items", row_cap=5)
    assert result.row_count == 5
    assert result.truncated


def test_deterministic_seed():
    a = run_query("SELECT count(*) FROM orders", 10).rows[0][0]
    b = run_query("SELECT count(*) FROM orders", 10).rows[0][0]
    assert a == b == 1500


def test_schema_link_finds_relevant_tables():
    linked = link_tables("revenue by product category")
    assert "products" in linked
