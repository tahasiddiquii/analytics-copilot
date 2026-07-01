"""The engine — a question in, a validated, executed, charted answer out.

The graph, made explicit: plan -> schema-link -> generate -> validate -> execute, looping back to
generate on an execution error (bounded by ``max_retries``), then chart and explain. Validation sits
*between* the adaptive generation step and the database, which is the whole point of a graph workflow
over a free-running agent. In ``mock`` mode a deterministic planner drives it; ``gemini`` swaps in the
Google ADK graph through the same seam.
"""

from __future__ import annotations

from analyst.chart import choose_chart, explain
from analyst.config import Settings, get_settings
from analyst.execute import execute
from analyst.schema_link import link_tables
from analyst.schemas import Answer, GeneratedSQL, Step, Trace
from analyst.tracing import Tracer
from analyst.validate import validate

# gemini-flash-class prices, USD per 1M tokens.
_PRICE_IN, _PRICE_OUT = 0.075, 0.30


class Engine:
    def __init__(self, settings: Settings | None = None, tracer: Tracer | None = None) -> None:
        self.settings = settings or get_settings()
        self.tracer = tracer or Tracer()

    def _generate(self, question: str, attempt: int) -> GeneratedSQL | None:
        if self.settings.provider == "gemini":  # pragma: no cover - requires keys
            from analyst.agents_adk import generate_sql

            return generate_sql(question, attempt, self.settings)
        from analyst.generate import generate

        return generate(question, attempt)

    def ask(self, question: str) -> Answer:
        linked = link_tables(question)
        steps: list[Step] = [Step(stage="schema_link", detail=f"linked tables: {', '.join(linked) or 'none'}")]

        gen: GeneratedSQL | None = None
        safe_sql: str | None = None
        result = None
        error: str | None = None
        attempts = 0

        for attempt in range(self.settings.max_retries + 1):
            attempts = attempt + 1
            gen = self._generate(question, attempt)
            if gen is None:
                error = "question is outside the copilot's supported scope"
                steps.append(Step(stage="generate", detail=error))
                break
            steps.append(Step(stage="generate", detail=f"attempt {attempts}: intent={gen.intent}"))

            validation = validate(gen.sql, self.settings.row_cap)
            if not validation.ok:
                error = f"blocked by SQL validator: {validation.reason}"
                steps.append(Step(stage="validate", detail=error))
                break  # a rejected statement is not something we retry blindly
            steps.append(Step(stage="validate", detail="passed: read-only, allow-listed, LIMIT-bounded"))
            safe_sql = validation.safe_sql

            result, exec_err = execute(safe_sql, self.settings.row_cap)
            if exec_err is None:
                error = None
                steps.append(Step(stage="execute", detail=f"{result.row_count} row(s)" + (" (capped)" if result.truncated else "")))
                break
            error = f"execution error: {exec_err}"
            steps.append(Step(stage="execute", detail=f"attempt {attempts} failed: {exec_err}; self-correcting"))
            result = None

        answer = self._assemble(question, gen, safe_sql, result, error, attempts, steps)
        self.tracer.record(answer)
        return answer

    def _assemble(self, question, gen, safe_sql, result, error, attempts, steps) -> Answer:
        tokens_in = 120 + len(question.split()) * 2
        tokens_out = len(gen.sql.split()) if gen else 8
        cost = round(attempts * (tokens_in / 1e6 * _PRICE_IN + tokens_out / 1e6 * _PRICE_OUT), 6)
        trace = Trace(
            provider=self.settings.provider, model=self.settings.model, steps=steps,
            attempts=attempts, tokens_in=tokens_in * attempts, tokens_out=tokens_out * attempts, cost_usd=cost,
        )

        if result is not None and gen is not None and safe_sql is not None:
            chart = choose_chart(result)
            steps.append(Step(stage="chart", detail=chart.kind.value))
            steps.append(Step(stage="explain", detail="answer explained"))
            return Answer(
                question=question, sql=safe_sql, valid=True, result=result, chart=chart,
                explanation=explain(question, gen, result), tables_used=gen.tables,
                needs_review=False, trace=trace,
            )
        return Answer(
            question=question, sql=(gen.sql if gen else None), valid=False,
            explanation="", tables_used=(gen.tables if gen else []),
            needs_review=True, error=error or "no result produced", trace=trace,
        )
