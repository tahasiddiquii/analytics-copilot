"""Evaluation — execution accuracy, the way text-to-SQL is actually judged.

For each labelled question the copilot's SQL is run and its result set compared to the gold query's
result set (values, order-insensitive). We report execution accuracy, the valid-SQL rate, how many
answers needed self-correction, and how many hard questions the planner honestly declines. CI fails
if execution accuracy regresses below threshold.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from analyst.config import Settings, get_settings
from analyst.data import load_questions
from analyst.engine import Engine
from analyst.schemas import QueryResult
from analyst.warehouse import run_query

THRESHOLD = 0.75


def _norm(result: QueryResult) -> list[tuple]:
    def cell(v: object) -> object:
        return round(v, 2) if isinstance(v, float) else v

    return sorted([tuple(cell(v) for v in row) for row in result.rows], key=lambda r: repr(r))


def _matches(got: QueryResult, gold: QueryResult) -> bool:
    return _norm(got) == _norm(gold)


@dataclass
class EvalReport:
    n: int
    answerable: int
    correct: int
    valid_sql: int
    self_corrected: int
    declined: int
    avg_cost_usd: float
    execution_accuracy: float
    valid_sql_rate: float
    failures: list[str] = field(default_factory=list)

    def passed(self) -> bool:
        return not self.failures


def evaluate(settings: Settings | None = None) -> EvalReport:
    settings = settings or get_settings()
    engine = Engine(settings)
    rows = [q for q in load_questions() if q.get("answerable", True)]

    correct = valid = self_corrected = declined = 0
    total_cost = 0.0
    for q in rows:
        answer = engine.ask(q["question"])
        total_cost += answer.trace.cost_usd
        if not answer.valid or answer.result is None:
            declined += 1
            continue
        valid += 1
        gold = run_query(q["gold_sql"], settings.row_cap)
        if _matches(answer.result, gold):
            correct += 1
            if answer.trace.attempts > 1:
                self_corrected += 1

    accuracy = round(correct / len(rows), 3) if rows else 1.0
    report = EvalReport(
        n=len(load_questions()),
        answerable=len(rows),
        correct=correct,
        valid_sql=valid,
        self_corrected=self_corrected,
        declined=declined,
        avg_cost_usd=round(total_cost / len(rows), 6) if rows else 0.0,
        execution_accuracy=accuracy,
        valid_sql_rate=round(valid / len(rows), 3) if rows else 1.0,
    )
    if accuracy < THRESHOLD:
        report.failures.append(f"execution_accuracy {accuracy} < {THRESHOLD}")
    return report


def write_markdown(report: EvalReport, path: Path) -> None:
    lines = [
        "# analytics-copilot — evaluation report",
        "",
        f"Execution accuracy over **{report.answerable}** answerable questions "
        f"(text-to-SQL is judged on whether the result set matches the gold query).",
        "",
        f"- **Execution accuracy: {report.execution_accuracy:.3f}** (gate: >= {THRESHOLD})",
        f"- Valid-SQL rate: {report.valid_sql_rate:.3f}",
        f"- Self-corrected (a wrong first draft fixed on retry): {report.self_corrected}",
        f"- Honestly declined (out of the planner's scope, e.g. window functions / anti-joins): {report.declined}",
        f"- Cost: ${report.avg_cost_usd:.5f} per question",
        "",
        f"**Gate: {'PASSED' if report.passed() else 'FAILED — ' + '; '.join(report.failures)}**",
    ]
    path.write_text("\n".join(lines) + "\n")
