"""FastAPI backend for the analytics copilot.

Ask a question and get back the SQL, the result, a chart spec, and an explanation, or stream the
graph steps as they run. The schema endpoint powers the UI's schema explorer; sample questions seed
the chat.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from analyst.catalog import CATALOG, schema_text
from analyst.config import get_settings
from analyst.data import load_questions
from analyst.engine import Engine

app = FastAPI(title="analytics-copilot", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[get_settings().web_origin, "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Ask(BaseModel):
    question: str


def _engine() -> Engine:
    return Engine(get_settings())


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "provider": get_settings().provider}


@app.get("/schema")
def schema() -> dict:
    return {"text": schema_text(), "tables": [t.model_dump() for t in CATALOG]}


@app.get("/questions")
def questions() -> list[str]:
    return [q["question"] for q in load_questions()]


@app.post("/ask")
def ask(body: Ask) -> dict:
    return _engine().ask(body.question).model_dump(mode="json")


@app.get("/stream/ask")
async def stream_ask(q: str) -> EventSourceResponse:
    async def gen() -> AsyncGenerator[dict, None]:
        answer = _engine().ask(q)
        for step in answer.trace.steps:
            await asyncio.sleep(0.12)
            yield {"event": "step", "data": json.dumps(step.model_dump())}
        yield {"event": "done", "data": json.dumps(answer.model_dump(mode="json"))}

    return EventSourceResponse(gen())
