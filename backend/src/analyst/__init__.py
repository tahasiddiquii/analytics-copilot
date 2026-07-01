"""analytics-copilot — a text-to-SQL analytics copilot as a safe graph workflow.

Schema-linking, SQL generation, deterministic sqlglot AST validation (read-only, allow-listed,
LIMIT-bounded), sandboxed DuckDB execution, self-correction, charting, and an execution-accuracy
eval gate. Runs fully offline with a deterministic planner; ``ANALYST_PROVIDER=gemini`` switches to
the Google ADK graph workflow.
"""

from __future__ import annotations

from analyst.catalog import schema_text
from analyst.config import Settings, get_settings
from analyst.data import load_questions
from analyst.engine import Engine
from analyst.evals import evaluate
from analyst.schemas import Answer, GeneratedSQL, ValidationResult
from analyst.validate import validate

__version__ = "0.1.0"

__all__ = [
    "Answer",
    "Engine",
    "GeneratedSQL",
    "Settings",
    "ValidationResult",
    "evaluate",
    "get_settings",
    "load_questions",
    "schema_text",
    "validate",
    "__version__",
]
