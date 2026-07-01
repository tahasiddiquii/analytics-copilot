"""Configuration — provider, model, and the guardrail limits (row cap, retries, cost ceiling).

Default provider is ``mock``: a deterministic offline planner so the copilot runs, tests, and gates
CI with no keys and no external database (DuckDB in-process). ``ANALYST_PROVIDER=gemini`` switches to
the Google ADK graph workflow. The safety limits (read-only, row cap, statement timeout) are policy,
not suggestions.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ANALYST_", env_file=".env", extra="ignore")

    # "mock" (offline deterministic, default) | "gemini" (real Google ADK graph).
    provider: str = "mock"
    model: str = "gemini-flash-latest"

    # Every query is capped and read-only; a generated statement without a LIMIT gets one injected.
    row_cap: int = 1000
    # Self-correction: how many times to feed an execution error back and regenerate.
    max_retries: int = 2
    # Cost ceiling per question (USD).
    cost_ceiling_usd: float = 0.20

    # CORS origin for the Next.js frontend.
    web_origin: str = "http://localhost:3000"


_CACHE: dict[str, Settings] = {}


def get_settings(name: str = "default") -> Settings:
    if name not in _CACHE:
        _CACHE[name] = Settings()
    return _CACHE[name]


def reset_settings(name: str = "default") -> None:
    _CACHE.pop(name, None)
