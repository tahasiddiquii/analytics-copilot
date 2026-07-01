"""Typed domain model for the analytics copilot.

A question becomes a generated SQL statement, a validation verdict, a bounded result set, a chart
spec, and a plain-language explanation. Every field is typed and serialisable so the API, the eval,
and the UI all see the same shape.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ChartKind(str, Enum):
    TABLE = "table"
    BAR = "bar"
    LINE = "line"


class Column(BaseModel):
    name: str
    type: str
    description: str = ""


class Table(BaseModel):
    name: str
    description: str = ""
    columns: list[Column] = Field(default_factory=list)

    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]


class ValidationResult(BaseModel):
    ok: bool
    reason: str = ""
    safe_sql: str | None = None  # the (possibly LIMIT-injected) statement cleared to run


class GeneratedSQL(BaseModel):
    sql: str
    intent: str = "generated"
    tables: list[str] = Field(default_factory=list)


class QueryResult(BaseModel):
    columns: list[str] = Field(default_factory=list)
    rows: list[list] = Field(default_factory=list)
    row_count: int = 0
    truncated: bool = False


class ChartSpec(BaseModel):
    kind: ChartKind = ChartKind.TABLE
    x: str | None = None
    y: str | None = None
    title: str = ""


class Step(BaseModel):
    stage: str  # plan | schema_link | generate | validate | execute | chart | explain
    detail: str


class Trace(BaseModel):
    provider: str = "mock"
    model: str = "mock"
    steps: list[Step] = Field(default_factory=list)
    attempts: int = 1  # 1 + self-corrections
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


class Answer(BaseModel):
    question: str
    sql: str | None = None
    valid: bool = False
    result: QueryResult | None = None
    chart: ChartSpec = Field(default_factory=ChartSpec)
    explanation: str = ""
    tables_used: list[str] = Field(default_factory=list)
    needs_review: bool = False
    error: str | None = None
    trace: Trace = Field(default_factory=Trace)
