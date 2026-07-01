"""Observability — a guarded Langfuse v4 (OpenTelemetry-native) mirror; a no-op without keys."""

from __future__ import annotations

import os
from typing import Any

from analyst.schemas import Answer


def _init_langfuse() -> Any | None:
    if not (os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")):
        return None
    try:  # pragma: no cover - requires keys
        from langfuse import Langfuse

        return Langfuse()
    except Exception:
        return None


class Tracer:
    def __init__(self, enabled: bool = True) -> None:
        self._client = _init_langfuse() if enabled else None

    @property
    def active(self) -> bool:
        return self._client is not None

    def record(self, answer: Answer) -> None:  # pragma: no cover - requires keys
        if self._client is None:
            return
        try:
            with self._client.start_as_current_span(name="ask") as span:
                span.update(metadata={"valid": answer.valid, "attempts": answer.trace.attempts, "sql": answer.sql})
                self._client.score_current_span(name="valid", value=1.0 if answer.valid else 0.0)
        except Exception:
            pass
