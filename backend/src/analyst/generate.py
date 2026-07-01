"""Offline NL->SQL generation — a deterministic intent planner.

This is the mock "brain": it recognises a fixed set of analytics intents and emits correct SQL for
the star schema, so the pipeline is reproducible with no model. The real Gemini path
(``agents_adk.py``) plugs in behind the same interface. One intent deliberately emits a wrong first
draft that fails execution, so the engine's self-correction loop is exercised honestly.
"""

from __future__ import annotations

import re

from analyst.schemas import GeneratedSQL

_REVENUE = "sum(oi.quantity * oi.unit_price)"


def _top_n(q: str, default: int = 5) -> int:
    m = re.search(r"top\s+(\d+)", q)
    return int(m.group(1)) if m else default


def generate(question: str, attempt: int = 0) -> GeneratedSQL | None:
    q = question.lower().strip()

    def g(sql: str, intent: str, tables: list[str]) -> GeneratedSQL:
        return GeneratedSQL(sql=" ".join(sql.split()), intent=intent, tables=tables)

    # --- revenue rollups ---
    if "revenue" in q and ("by month" in q or "monthly" in q or "over time" in q or "per month" in q):
        return g(f"SELECT strftime(o.order_date, '%Y-%m') AS month, round({_REVENUE}, 2) AS revenue "
                 "FROM order_items oi JOIN orders o ON oi.order_id = o.order_id "
                 "GROUP BY month ORDER BY month", "revenue_by_month", ["order_items", "orders"])
    if "revenue" in q and "category" in q:
        return g(f"SELECT p.category, round({_REVENUE}, 2) AS revenue FROM order_items oi "
                 "JOIN products p ON oi.product_id = p.product_id GROUP BY p.category ORDER BY revenue DESC",
                 "revenue_by_category", ["order_items", "products"])
    if "revenue" in q and "plan" in q:
        return g(f"SELECT c.plan, round({_REVENUE}, 2) AS revenue FROM order_items oi "
                 "JOIN orders o ON oi.order_id = o.order_id JOIN customers c ON o.customer_id = c.customer_id "
                 "GROUP BY c.plan ORDER BY revenue DESC", "revenue_by_plan", ["order_items", "orders", "customers"])
    if "revenue" in q and ("total" in q or "overall" in q or "how much" in q or q.strip() in {"revenue", "what is the revenue"}):
        return g(f"SELECT round({_REVENUE}, 2) AS revenue FROM order_items oi", "total_revenue", ["order_items"])

    # --- top-k ---
    if "top" in q and "product" in q:
        return g(f"SELECT p.name, round({_REVENUE}, 2) AS revenue FROM order_items oi "
                 "JOIN products p ON oi.product_id = p.product_id GROUP BY p.name "
                 f"ORDER BY revenue DESC LIMIT {_top_n(q)}", "top_products", ["order_items", "products"])
    if "top" in q and "customer" in q:
        return g(f"SELECT c.name, round({_REVENUE}, 2) AS spend FROM order_items oi "
                 "JOIN orders o ON oi.order_id = o.order_id JOIN customers c ON o.customer_id = c.customer_id "
                 f"GROUP BY c.name ORDER BY spend DESC LIMIT {_top_n(q)}", "top_customers", ["order_items", "orders", "customers"])
    if "top" in q and ("category" in q or "categories" in q) and ("unit" in q or "sold" in q or "quantity" in q):
        return g("SELECT p.category, sum(oi.quantity) AS units FROM order_items oi "
                 "JOIN products p ON oi.product_id = p.product_id GROUP BY p.category ORDER BY units DESC",
                 "top_categories_units", ["order_items", "products"])

    # --- counts / distributions ---
    if ("customers" in q or "customer" in q) and ("by country" in q or "per country" in q or "each country" in q or "which countries" in q):
        return g("SELECT country, count(*) AS customers FROM customers GROUP BY country ORDER BY customers DESC",
                 "customers_by_country", ["customers"])
    if "orders" in q and ("by status" in q or "per status" in q or "each status" in q):
        return g("SELECT status, count(*) AS orders FROM orders GROUP BY status ORDER BY orders DESC",
                 "orders_by_status", ["orders"])
    if ("new customers" in q or "signups" in q or "sign-ups" in q) and ("month" in q or "monthly" in q):
        return g("SELECT strftime(signup_date, '%Y-%m') AS month, count(*) AS new_customers FROM customers "
                 "GROUP BY month ORDER BY month", "signups_by_month", ["customers"])

    if re.search(r"how many customers|number of customers|total customers|count of customers", q) and "country" not in q:
        return g("SELECT count(*) AS customers FROM customers", "total_customers", ["customers"])
    if re.search(r"how many orders|number of orders|total orders|count of orders", q) and "status" not in q and "20" not in q:
        return g("SELECT count(*) AS orders FROM orders", "total_orders", ["orders"])
    if re.search(r"how many products|number of products|total products", q):
        return g("SELECT count(*) AS products FROM products", "total_products", ["products"])

    if "completed orders" in q or ("completed" in q and "orders" in q):
        return g("SELECT count(*) AS completed_orders FROM orders WHERE status = 'completed'", "completed_orders", ["orders"])
    m = re.search(r"orders (?:placed )?in (\d{4})", q)
    if m:
        return g(f"SELECT count(*) AS orders FROM orders WHERE year(order_date) = {m.group(1)}", "orders_in_year", ["orders"])

    if ("average" in q or "avg" in q) and "price" in q:
        return g("SELECT round(avg(price), 2) AS avg_price FROM products", "avg_price", ["products"])
    if ("average" in q or "avg" in q) and "order" in q and ("value" in q or "size" in q):
        # A deliberately-wrong first draft (references a column that does not exist) -> execution error -> retry.
        if attempt == 0:
            return g("SELECT round(avg(order_total), 2) AS avg_order_value FROM "
                     "(SELECT o.order_id, sum(oi.quantity * oi.unit_price) AS revenue FROM order_items oi "
                     "JOIN orders o ON oi.order_id = o.order_id GROUP BY o.order_id) t", "avg_order_value", ["order_items", "orders"])
        return g("SELECT round(avg(revenue), 2) AS avg_order_value FROM "
                 "(SELECT o.order_id, sum(oi.quantity * oi.unit_price) AS revenue FROM order_items oi "
                 "JOIN orders o ON oi.order_id = o.order_id GROUP BY o.order_id) t", "avg_order_value", ["order_items", "orders"])

    m = re.search(r"(?:customers|how many customers).*(free|pro|enterprise) plan|(free|pro|enterprise) (?:plan )?customers", q)
    if m:
        plan = next(x for x in m.groups() if x)
        return g(f"SELECT count(*) AS customers FROM customers WHERE plan = '{plan}'", "customers_on_plan", ["customers"])

    m = re.search(r"products in (?:the )?(\w+)", q)
    if m and "category" not in m.group(1):
        cat = m.group(1).capitalize()
        return g(f"SELECT name, price FROM products WHERE category = '{cat}' ORDER BY price DESC", "products_in_category", ["products"])

    return None  # out of the copilot's supported scope -> the engine declines rather than guessing
