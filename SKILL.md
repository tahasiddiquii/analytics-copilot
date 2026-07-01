---
name: text-to-sql
description: >
  Answer a natural-language analytics question by generating a single read-only SQL query, validating
  it against a schema allow-list, executing it in a bounded sandbox, and returning a result, a chart,
  and an explanation. Self-correct on execution errors; decline questions outside scope rather than
  guess. Use when turning English questions into safe SQL over a known schema.
---

# Text-to-SQL skill

A portable contract for answering a question with SQL, safely. The implementation lives in
`backend/src/analyst/`, but the contract below is what makes it reproducible and safe whichever model
writes the SQL.

## The pipeline (a graph, not a free-running agent)

```
schema-link -> generate -> validate -> execute -> (retry on error) -> chart -> explain
```

The validator sits between generation and the database. That ordering is the whole point.

## Generate

Given the question and the linked schema, produce **exactly one** DuckDB `SELECT`. Reference only
tables in the schema. Never emit DDL, DML, multiple statements, or filesystem functions.

## Validate (deterministic, non-negotiable)

Parse the SQL to an AST (sqlglot) and clear it only if all hold:

- it is a single statement, and a `SELECT` / `WITH` / `UNION` of selects;
- it contains no `INSERT` / `UPDATE` / `DELETE` / `DROP` / `ALTER` / `CREATE` / `ATTACH` / `COPY` / `INSTALL`;
- every table is on the allow-list (CTE names excepted);
- no filesystem functions (`read_csv`, `read_parquet`, `glob`, ...);
- a `LIMIT` is present and within the row cap (injected or clamped if not).

Reject, do not sanitise by hand. String matching is not a parser.

## Execute and self-correct

Run the cleared SQL read-only, capped. On an execution error, feed the error back and regenerate,
bounded by a retry limit. If still failing, or the question is out of scope, **decline** and flag for
review rather than return a wrong answer.

## Output

`{ sql, valid, result, chart, explanation, tables_used, needs_review, trace }`. The chart kind is
inferred from the result shape (time series -> line, category breakdown -> bar, else table).

## Invocation

```bash
analyst ask --q "top 5 products by revenue"
analyst eval    # execution accuracy over the gold set
```

```python
from analyst import Engine
answer = Engine().ask("revenue by month")
answer.sql, answer.result, answer.chart   # validated SQL + bounded result + chart spec
```
