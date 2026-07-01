"""SQL safety validation with a real parser (sqlglot), not string matching.

A generated statement is parsed to an AST and cleared only if it is a single read-only query that
touches allow-listed tables and carries a bounded LIMIT. Anything else (DDL, DML, multiple
statements, filesystem functions like ``read_csv``, unknown tables) is rejected before it can reach
the database. This is what makes "let an LLM write SQL against prod" defensible.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp

from analyst.catalog import allow_tables
from analyst.schemas import ValidationResult

# Statement/command node types that must never appear in a read-only analytics query.
_FORBIDDEN_NODES = (
    exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Alter, exp.Create,
    exp.Command, exp.Set, exp.Use, exp.Merge,
)
# DuckDB functions that touch the filesystem or load extensions.
_FORBIDDEN_FUNCS = {
    "read_csv", "read_csv_auto", "read_parquet", "read_json", "read_json_auto", "read_text",
    "glob", "parquet_scan", "csv_scan", "install", "load", "attach", "copy",
}


def validate(sql: str, row_cap: int, allowed: set[str] | None = None) -> ValidationResult:
    allowed = {a.lower() for a in (allowed or allow_tables())}
    try:
        statements = [s for s in sqlglot.parse(sql, read="duckdb") if s is not None]
    except Exception as exc:  # noqa: BLE001 - surface a clean reason to the caller
        return ValidationResult(ok=False, reason=f"could not parse SQL: {exc}")

    if len(statements) != 1:
        return ValidationResult(ok=False, reason="only a single statement is allowed")
    stmt = statements[0]

    if not isinstance(stmt, exp.Select | exp.Union | exp.With | exp.Subquery):
        return ValidationResult(ok=False, reason=f"only SELECT queries are allowed (got {type(stmt).__name__})")

    for node in stmt.walk():
        if isinstance(node, _FORBIDDEN_NODES):
            return ValidationResult(ok=False, reason=f"{type(node).__name__} is not allowed (read-only only)")

    for fn in stmt.find_all(exp.Anonymous):
        if (fn.name or "").lower() in _FORBIDDEN_FUNCS:
            return ValidationResult(ok=False, reason=f"function {fn.name}() is not allowed")

    cte_names = {c.alias_or_name.lower() for c in stmt.find_all(exp.CTE)}
    for tbl in stmt.find_all(exp.Table):
        name = tbl.name.lower()
        if name in cte_names:
            continue
        if name not in allowed:
            return ValidationResult(ok=False, reason=f"table '{tbl.name}' is not in the allow-list")

    stmt = _enforce_limit(stmt, row_cap)
    return ValidationResult(ok=True, safe_sql=stmt.sql(dialect="duckdb"))


def _enforce_limit(stmt: exp.Expression, row_cap: int) -> exp.Expression:
    limits = list(stmt.find_all(exp.Limit))
    if not limits:
        return stmt.limit(row_cap)
    for lim in limits:
        try:
            if int(lim.expression.name) > row_cap:
                lim.set("expression", exp.Literal.number(row_cap))
        except (AttributeError, ValueError):
            lim.set("expression", exp.Literal.number(row_cap))
    return stmt
