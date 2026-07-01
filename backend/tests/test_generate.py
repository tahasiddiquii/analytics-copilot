from __future__ import annotations

from analyst.generate import generate


def test_total_revenue_intent():
    g = generate("What is the total revenue?")
    assert g is not None and g.intent == "total_revenue" and "sum" in g.sql.lower()


def test_top_n_is_parsed():
    g = generate("Top 3 products by revenue")
    assert g is not None and "limit 3" in g.sql.lower()


def test_self_correction_changes_the_draft():
    first = generate("What is the average order value?", attempt=0)
    fixed = generate("What is the average order value?", attempt=1)
    assert first is not None and fixed is not None
    assert "order_total" in first.sql  # the deliberately-wrong column
    assert "order_total" not in fixed.sql


def test_out_of_scope_returns_none():
    assert generate("Which customers have never placed an order?") is None
