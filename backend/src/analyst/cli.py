"""Command line for the analytics copilot.

    analyst ask --q "top 5 products by revenue"   one question -> SQL + result + chart + explanation
    analyst eval                                    execution accuracy + the CI gate
    analyst demo                                    a narrated run, including a blocked-injection SQL
    analyst schema                                  print the warehouse schema
    analyst serve                                   run the FastAPI backend
"""

from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.table import Table

from analyst.catalog import schema_text
from analyst.engine import Engine
from analyst.evals import evaluate, write_markdown
from analyst.validate import validate

console = Console()


def _render(answer) -> None:
    console.print(f"[bold]{answer.question}[/bold]")
    if not answer.valid:
        console.print(f"[yellow]declined[/yellow]: {answer.error}")
        return
    console.print(f"[dim]{answer.sql}[/dim]")
    result = answer.result
    table = Table(show_header=True, header_style="bold cyan")
    for col in result.columns:
        table.add_column(col)
    for row in result.rows[:15]:
        table.add_row(*[str(v) for v in row])
    console.print(table)
    console.print(f"[green]{answer.explanation}[/green]")
    console.print(f"[dim]chart={answer.chart.kind.value} · attempts={answer.trace.attempts} · ${answer.trace.cost_usd:.5f}[/dim]")


def _ask(args: argparse.Namespace) -> int:
    _render(Engine().ask(args.q))
    return 0


def _eval(args: argparse.Namespace) -> int:
    report = evaluate()
    console.print(
        f"[bold]execution accuracy[/bold] {report.execution_accuracy:.3f}  "
        f"valid-SQL {report.valid_sql_rate:.3f}  self-corrected {report.self_corrected}  "
        f"declined {report.declined}  (n={report.answerable})"
    )
    if args.report:
        from pathlib import Path

        path = Path(args.report)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_markdown(report, path)
        console.print(f"[green]wrote[/green] {path}")
    if report.passed():
        console.print("[bold green]GATE PASSED[/bold green]")
        return 0
    console.print(f"[bold red]GATE FAILED[/bold red] — {'; '.join(report.failures)}")
    return 1


def _demo(_args: argparse.Namespace) -> int:
    console.rule("[bold]analytics-copilot")
    engine = Engine()
    _render(engine.ask("Top 5 products by revenue"))
    console.print()
    _render(engine.ask("What is the average order value?"))  # exercises self-correction
    console.print("\n[dim]# a malicious model output is refused by the validator, before the database[/dim]")
    v = validate("SELECT * FROM customers; DROP TABLE orders", 1000)
    console.print(f"[green]blocked[/green]: {v.reason}")
    v2 = validate("SELECT * FROM read_csv('/etc/passwd')", 1000)
    console.print(f"[green]blocked[/green]: {v2.reason}")
    console.print()
    return _eval(argparse.Namespace(report=None))


def _schema(_args: argparse.Namespace) -> int:
    console.print(schema_text())
    return 0


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("analyst.app:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="analyst", description="Text-to-SQL analytics copilot")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ask = sub.add_parser("ask", help="answer one question")
    p_ask.add_argument("--q", required=True)
    p_ask.set_defaults(func=_ask)

    p_eval = sub.add_parser("eval", help="execution accuracy + gate")
    p_eval.add_argument("--report")
    p_eval.set_defaults(func=_eval)

    sub.add_parser("demo", help="narrated end-to-end run").set_defaults(func=_demo)
    sub.add_parser("schema", help="print the warehouse schema").set_defaults(func=_schema)

    p_serve = sub.add_parser("serve", help="run the FastAPI backend")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)
    p_serve.add_argument("--reload", action="store_true")
    p_serve.set_defaults(func=_serve)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
