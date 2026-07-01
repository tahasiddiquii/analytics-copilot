"""Choose a chart for a result, and explain the answer in plain language."""

from __future__ import annotations

from analyst.schemas import ChartKind, ChartSpec, GeneratedSQL, QueryResult

_TIME_HINTS = ("month", "date", "day", "week", "year", "quarter")


def _is_numeric(result: QueryResult, col_index: int) -> bool:
    return all(isinstance(row[col_index], (int, float)) for row in result.rows if row[col_index] is not None) and bool(result.rows)


def choose_chart(result: QueryResult) -> ChartSpec:
    if len(result.columns) != 2 or result.row_count < 2 or not _is_numeric(result, 1):
        return ChartSpec(kind=ChartKind.TABLE)
    x, y = result.columns[0], result.columns[1]
    kind = ChartKind.LINE if any(h in x.lower() for h in _TIME_HINTS) else ChartKind.BAR
    return ChartSpec(kind=kind, x=x, y=y, title=f"{y} by {x}")


def explain(question: str, gen: GeneratedSQL, result: QueryResult) -> str:
    n = result.row_count
    if n == 1 and len(result.columns) == 1:
        value = result.rows[0][0]
        return f"The answer to \u201c{question.strip()}\u201d is {value} (via the {gen.intent} query over {', '.join(gen.tables)})."
    shape = f"{n} row{'s' if n != 1 else ''}" + (" (capped)" if result.truncated else "")
    return f"Ran the {gen.intent} query over {', '.join(gen.tables)}, returning {shape} across columns: {', '.join(result.columns)}."
