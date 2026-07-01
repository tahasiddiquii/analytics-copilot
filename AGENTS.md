# AGENTS.md

Working notes for anyone (human or agent) changing this repo.

## What this is

A text-to-SQL analytics copilot, full stack. A graph workflow turns an English question into a
read-only SQL query, validates it with a real parser before it touches the database, runs it in a
bounded DuckDB sandbox, self-corrects on errors, and returns a result, a chart, and an explanation.
Offline by default with a deterministic planner; `ANALYST_PROVIDER=gemini` swaps in the Google ADK
graph.

## Golden rules

- **The validator is the safety boundary.** Generated SQL is parsed to an AST and cleared only if it
  is a single read-only, allow-listed, LIMIT-bounded query. Never bypass `validate()`, and never
  execute SQL that did not come back as `safe_sql`.
- **Offline, deterministic, zero-key by default.** `ANALYST_PROVIDER=mock` runs with no keys and no
  external database (DuckDB in-process, seeded). Keep it that way.
- **Decline, do not guess.** A question outside the planner's scope returns `valid=False`, not a
  plausible-but-wrong answer. The eval keeps a few of these on purpose.
- **Honest metrics.** Numbers come from `analyst eval` (execution accuracy against gold result sets).
  Reproduce them; do not hand-edit.

## Layout

```
backend/
  src/analyst/
    catalog.py warehouse.py         schema + seeded DuckDB
    schema_link.py                  which tables a question needs (embeddings)
    generate.py                     deterministic NL->SQL planner (+ a self-correction case)
    agents_adk.py                   real Google ADK / Gemini path (guarded)
    validate.py                     sqlglot AST validation (the safety boundary)
    execute.py chart.py             sandboxed execution + chart/explanation
    engine.py                       the graph: link -> generate -> validate -> execute -> retry
    evals.py                        execution-accuracy gate
    app.py cli.py                   API + CLI
  data/questions.jsonl              gold NL -> SQL set
  tests/                            43 tests (incl. the validator attack battery + API)
frontend/                          Next.js copilot (chat, SVG chart, result table, trace)
```

## Local workflow

```bash
make install && make web
make ci                 # ruff + pytest + execution-accuracy gate
make serve              # API on :8000
make dev                # copilot on :3000
```

## Scope / ethics

The warehouse is synthetic (seeded RNG). Execution is read-only by construction. The validator is the
reusable, security-relevant piece; treat changes to it with care and cover them with tests.
