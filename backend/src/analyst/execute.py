"""Sandboxed execution — run cleared SQL, capture errors instead of raising.

The statement handed here has already passed validation (read-only, allow-listed, LIMIT-bounded).
Execution returns either a bounded result or a clean error string, which the engine feeds back into
the self-correction loop.
"""

from __future__ import annotations

from analyst.schemas import QueryResult
from analyst.warehouse import run_query


def execute(safe_sql: str, row_cap: int) -> tuple[QueryResult | None, str | None]:
    try:
        return run_query(safe_sql, row_cap), None
    except Exception as exc:  # noqa: BLE001 - the error text is the signal for self-correction
        return None, str(exc).splitlines()[0][:200]
