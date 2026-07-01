"""The warehouse schema catalogue — tables, columns, descriptions, and the allow-lists.

This is the single source of truth for both schema-linking (which tables a question needs) and for
the SQL validator's allow-list (which tables a generated statement may touch). A star schema for a
small SaaS/e-commerce business.
"""

from __future__ import annotations

from analyst.schemas import Column, Table

CATALOG: list[Table] = [
    Table(
        name="customers",
        description="One row per customer account, with country and subscription plan.",
        columns=[
            Column(name="customer_id", type="INTEGER", description="primary key"),
            Column(name="name", type="VARCHAR", description="customer display name"),
            Column(name="country", type="VARCHAR", description="ISO country name"),
            Column(name="plan", type="VARCHAR", description="subscription plan: free, pro, or enterprise"),
            Column(name="signup_date", type="DATE", description="date the customer signed up"),
        ],
    ),
    Table(
        name="products",
        description="Catalogue of products for sale, with category and list price.",
        columns=[
            Column(name="product_id", type="INTEGER", description="primary key"),
            Column(name="name", type="VARCHAR", description="product name"),
            Column(name="category", type="VARCHAR", description="product category"),
            Column(name="price", type="DECIMAL", description="list unit price in USD"),
        ],
    ),
    Table(
        name="orders",
        description="One row per order placed by a customer.",
        columns=[
            Column(name="order_id", type="INTEGER", description="primary key"),
            Column(name="customer_id", type="INTEGER", description="foreign key to customers"),
            Column(name="order_date", type="DATE", description="date the order was placed"),
            Column(name="status", type="VARCHAR", description="order status: completed, pending, or cancelled"),
        ],
    ),
    Table(
        name="order_items",
        description="Line items within an order; revenue is quantity * unit_price.",
        columns=[
            Column(name="order_id", type="INTEGER", description="foreign key to orders"),
            Column(name="product_id", type="INTEGER", description="foreign key to products"),
            Column(name="quantity", type="INTEGER", description="units purchased"),
            Column(name="unit_price", type="DECIMAL", description="price per unit at time of sale in USD"),
        ],
    ),
]

_BY_NAME = {t.name: t for t in CATALOG}


def table(name: str) -> Table | None:
    return _BY_NAME.get(name)


def allow_tables() -> set[str]:
    return set(_BY_NAME)


def allow_columns() -> set[str]:
    return {c.name for t in CATALOG for c in t.columns}


def schema_text() -> str:
    """A compact schema description for a prompt or the UI."""
    lines = []
    for t in CATALOG:
        cols = ", ".join(f"{c.name} {c.type}" for c in t.columns)
        lines.append(f"{t.name}({cols})  -- {t.description}")
    return "\n".join(lines)
