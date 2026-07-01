"""Real graph workflow — Google ADK 2.0 (Gemini), activated only when ``ANALYST_PROVIDER=gemini``.

The offline default never imports this. It runs an ADK agent that is given the linked schema and must
return a single SELECT; the returned SQL then goes through the *same* deterministic validator and
sandboxed executor as the mock path, so the safety guarantees are identical whichever brain writes the
SQL. Self-correction passes the prior execution error back into the prompt.
"""

from __future__ import annotations

from analyst.catalog import schema_text
from analyst.config import Settings
from analyst.schema_link import link_tables
from analyst.schemas import GeneratedSQL

_INSTRUCTION = (
    "You are a careful analytics engineer. Given a question and a database schema, return exactly one "
    "read-only DuckDB SELECT statement that answers it. Rules: SELECT only (no INSERT/UPDATE/DELETE/DDL), "
    "reference only the given tables, and never use filesystem functions. Return only the SQL."
)


def generate_sql(question: str, attempt: int, settings: Settings) -> GeneratedSQL | None:  # pragma: no cover - requires keys
    from google.adk import Agent
    from google.adk.runners import InMemoryRunner

    tables = link_tables(question) or None
    schema = schema_text()
    prompt = f"Schema:\n{schema}\n\nQuestion: {question}\nReturn one DuckDB SELECT."
    if attempt > 0:
        prompt += "\nYour previous SQL failed to execute; fix the error and return corrected SQL."

    agent = Agent(name="sql_generator", model=settings.model, instruction=_INSTRUCTION)
    runner = InMemoryRunner(agent=agent)
    text = runner.run(prompt).strip()
    sql = _extract_sql(text)
    if not sql:
        return None
    return GeneratedSQL(sql=sql, intent="gemini", tables=tables or [])


def _extract_sql(text: str) -> str:  # pragma: no cover - requires keys
    body = text
    if "```" in body:
        parts = body.split("```")
        body = max(parts, key=len)
        if body.lower().startswith("sql"):
            body = body[3:]
    return body.strip().rstrip(";").strip()
