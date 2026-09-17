"""Hybrid retrieval: vector cosine + FTS fused by reciprocal rank fusion."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from uuid import uuid4

from core.config import get_settings


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z_]{2,}", text.lower())


def fake_embed(text: str, dim: int | None = None) -> list[float]:
    """Deterministic bag-of-words embedding for tests / offline mode."""
    d = dim or get_settings().embedding_dim
    vec = [0.0] * d
    for tok in _tokenize(text):
        vec[hash(tok) % d] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=False))


def rrf_fuse(*ranked_lists: list[str], k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, doc_id in enumerate(ranked):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank + 1)
    return [doc_id for doc_id, _ in sorted(scores.items(), key=lambda kv: kv[1], reverse=True)]


@dataclass
class Chunk:
    id: str
    repo: str
    path: str
    start_line: int
    end_line: int
    content: str
    embedding: list[float]


@dataclass
class RetrievalResult:
    chunks: list[Chunk]
    empty: bool
    escalate: bool


@dataclass
class HybridRetriever:
    chunks: dict[str, Chunk] = field(default_factory=dict)

    def ingest(
        self,
        *,
        repo: str,
        path: str,
        start_line: int,
        end_line: int,
        content: str,
        embedding: list[float] | None = None,
        chunk_id: str | None = None,
    ) -> Chunk:
        chunk = Chunk(
            id=chunk_id or str(uuid4()),
            repo=repo,
            path=path,
            start_line=start_line,
            end_line=end_line,
            content=content,
            embedding=embedding or fake_embed(content),
        )
        self.chunks[chunk.id] = chunk
        return chunk

    def _vector_rank(self, query_vec: list[float], top_k: int) -> list[str]:
        scored = [
            (cid, cosine(query_vec, c.embedding))
            for cid, c in self.chunks.items()
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return [cid for cid, _ in scored[:top_k]]

    def _fts_rank(self, query: str, top_k: int) -> list[str]:
        q_tokens = set(_tokenize(query))
        scored: list[tuple[str, int]] = []
        for cid, c in self.chunks.items():
            overlap = len(q_tokens & set(_tokenize(c.content)))
            if overlap:
                scored.append((cid, overlap))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [cid for cid, _ in scored[:top_k]]

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 5,
        query_embedding: list[float] | None = None,
    ) -> RetrievalResult:
        if not self.chunks:
            return RetrievalResult(chunks=[], empty=True, escalate=True)
        qvec = query_embedding if query_embedding is not None else fake_embed(query)
        vector_ids = self._vector_rank(qvec, top_k=top_k * 2)
        fts_ids = self._fts_rank(query, top_k=top_k * 2)
        fused = rrf_fuse(vector_ids, fts_ids)[:top_k]
        chunks = [self.chunks[i] for i in fused if i in self.chunks]
        return RetrievalResult(chunks=chunks, empty=len(chunks) == 0, escalate=len(chunks) == 0)
