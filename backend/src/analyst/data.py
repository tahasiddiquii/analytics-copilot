"""Load the labelled question set (natural-language question + gold SQL)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path


def _data_file() -> Path:
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        candidate = parent / "data" / "questions.jsonl"
        if candidate.exists():
            return candidate
    raise FileNotFoundError("data/questions.jsonl not found")


@lru_cache(maxsize=1)
def load_questions() -> list[dict]:
    with _data_file().open() as fh:
        return [json.loads(line) for line in fh if line.strip()]
