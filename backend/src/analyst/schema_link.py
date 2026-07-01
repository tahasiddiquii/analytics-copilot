"""Schema linking — pick the tables a question is about.

With hundreds of tables you cannot put the whole schema in a prompt; you retrieve the relevant
slice. Here it is dependency-light hashing-trick embeddings over each table's name, description, and
columns, ranked by cosine to the question. The interface (embed + rank) is the one a real vector
store exposes over pgvector.
"""

from __future__ import annotations

import re

import numpy as np

from analyst.catalog import CATALOG

DIM = 256


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def embed(text: str) -> np.ndarray:
    vec = np.zeros(DIM)
    for tok in _tokens(text):
        vec[int.from_bytes(tok.encode(), "little") % DIM] += 1.0
    norm = np.linalg.norm(vec)
    return vec / norm if norm else vec


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    d = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / d) if d else 0.0


_TABLE_VECS = [
    (t.name, embed(f"{t.name} {t.description} " + " ".join(f"{c.name} {c.description}" for c in t.columns)))
    for t in CATALOG
]


def link_tables(question: str, k: int = 3, threshold: float = 0.05) -> list[str]:
    q = embed(question)
    scored = sorted(((name, _cosine(q, vec)) for name, vec in _TABLE_VECS), key=lambda x: x[1], reverse=True)
    return [name for name, score in scored[:k] if score >= threshold]
