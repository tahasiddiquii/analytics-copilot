# analytics-copilot

A text-to-SQL analytics copilot built as a graph workflow, where the interesting engineering is not
the SQL generation but the **deterministic validator that sits between the model and the database.**
Ask a question in English; get a read-only, allow-listed, LIMIT-bounded query, a result, a chart, and
an explanation. Full stack, offline by default.

[![ci](https://github.com/tahasiddiquii/analytics-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/tahasiddiquii/analytics-copilot/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.12-blue)
![next.js](https://img.shields.io/badge/next.js-15-black)
![license](https://img.shields.io/badge/license-MIT-green)
![offline](https://img.shields.io/badge/runs-offline%20%C2%B7%20zero--key-success)

"Let an LLM write SQL against our warehouse" is a great demo and a terrible idea, until you put a real
guardrail between the generated SQL and the database. This copilot does. Every generated statement is
parsed to an AST and cleared only if it is a single read-only query, touches allow-listed tables, and
carries a bounded `LIMIT`. Anything else, including a slipped-in `DROP TABLE` or a `read_csv('/etc/passwd')`,
is refused before it runs.

```bash
docker compose up          # API on :8000, copilot on :3000
# or:
cd backend && pip install -e ".[dev]" && analyst demo
```

Everything runs offline with a deterministic planner over an in-process DuckDB warehouse, no keys.
Set `ANALYST_PROVIDER=gemini` to run the real Google ADK graph workflow.

## The results (reproduce them)

`analyst eval` judges the copilot the way text-to-SQL is actually judged: run the generated SQL and
check whether its result set matches the gold query. Over 26 labelled questions:

- **Execution accuracy: 0.846** (gate: >= 0.75)
- Valid-SQL rate: 0.846
- Self-corrected (a wrong first draft fixed on retry): 1
- Honestly declined (window functions, anti-joins, medians): 4
- Cost: about $0.00002 per question

Accuracy is deliberately below 1.0. The planner declines genuinely hard questions (a month-over-month
growth window function, a "customers who never ordered" anti-join) rather than return something
plausible and wrong. See [backend/reports/eval_report_example.md](backend/reports/eval_report_example.md).

## What it does, and why it maps to the work

| Concern | How it is built | Try it |
| --- | --- | --- |
| Graph workflow | Explicit steps (Google ADK 2.0): schema-link, generate, validate, execute, chart, explain, with a bounded retry loop | `analyst ask --q "revenue by month"` |
| SQL safety | `sqlglot` AST validation: single read-only statement, table allow-list, no filesystem functions, forced LIMIT | `analyst demo` |
| Schema linking | Embedding similarity over column descriptions, so only the relevant tables reach the prompt | any question |
| Self-correction | An execution error is fed back and the query regenerated, bounded by a retry limit | "average order value" |
| Declines over guesses | Out-of-scope questions return `valid=false`, not a wrong answer | "forecast churn" |
| Charts and explanations | Chart kind inferred from result shape; a plain-language summary with SQL provenance | the console |
| Evaluation | Execution accuracy against gold result sets, gating CI | `analyst eval` |

## How it works

```mermaid
flowchart LR
    Q[question] --> L[schema-link]
    L --> G[generate SQL]
    G --> V{validate: AST, read-only, allow-list, LIMIT}
    V -->|rejected| X[refuse]
    V -->|cleared| E[execute in DuckDB sandbox]
    E -->|error| G
    E -->|ok| C[chart + explain]
```

The validator between `generate` and `execute` is what makes this defensible rather than a demo. The
reusable contract is in [SKILL.md](SKILL.md); the safety code is
[`validate.py`](backend/src/analyst/validate.py).

## The console

A Next.js copilot: ask a question, watch it become SQL, and see the chart, the result table, and the
full graph trace (including the retry when the first draft is wrong). Sample questions seed the chat.

## Stack (2026)

| Area | Choice |
| --- | --- |
| Graph workflow | Google ADK 2.0 (Gemini `gemini-flash-latest`), guarded; deterministic planner offline |
| SQL safety | sqlglot AST validation |
| Warehouse | DuckDB, in-process, seeded (no external database) |
| Backend | FastAPI, Pydantic v2, SSE streaming, Python 3.12 |
| Frontend | Next.js 15 (App Router), TypeScript, Tailwind, dependency-free SVG charts |
| Observability | Langfuse v4 (OpenTelemetry-native), guarded |

The pipeline depends only on `pydantic`, `duckdb`, `sqlglot`, `numpy`, and `rich`; the real model
runtime and Langfuse are optional extras, so the core stays fast, offline, and reproducible.

## Honest limits

- The planner is a deterministic intent mapper, not a general model, so the offline eval is
  reproducible. It genuinely declines hard questions; that is reported, not hidden.
- The warehouse is synthetic and seeded. The validator, not the data, is the point.
- Execution is read-only by construction; there is no write path to bypass.

## Development

```bash
make install && make web
make ci                 # ruff + pytest + execution-accuracy gate
make serve && make dev  # API on :8000, copilot on :3000
```

43 backend tests cover the validator attack battery, the intent planner, the self-correction loop, the
eval, and the API. The frontend gate is `tsc` plus a production build.

## Related work

Part of a portfolio of production-shaped AI systems:
[soc-triage-agent](https://github.com/tahasiddiquii/soc-triage-agent) ·
[llm-extraction-pipeline](https://github.com/tahasiddiquii/llm-extraction-pipeline) ·
[support-copilot](https://github.com/tahasiddiquii/support-copilot) ·
[llm-guardrails-redteam](https://github.com/tahasiddiquii/llm-guardrails-redteam) ·
[hybrid-graph-rag](https://github.com/tahasiddiquii/hybrid-graph-rag)

## License

MIT, Taha Siddiqui, 2026.
