"""Hybrid retrieval (M5)."""

from __future__ import annotations

from memory.retriever import HybridRetriever, rrf_fuse


def test_hybrid_vector_and_fts_contribute():
    r = HybridRetriever()
    r.ingest(
        repo="acme/demo",
        path="auth.py",
        start_line=1,
        end_line=10,
        content="def authenticate user password bcrypt hash",
    )
    r.ingest(
        repo="acme/demo",
        path="render.py",
        start_line=1,
        end_line=5,
        content="def render template html css",
    )
    result = r.retrieve("authenticate password bcrypt", top_k=2)
    assert not result.empty
    assert not result.escalate
    assert any("auth" in c.path for c in result.chunks)


def test_empty_index_escalates():
    r = HybridRetriever()
    result = r.retrieve("anything")
    assert result.empty
    assert result.escalate
    assert result.chunks == []


def test_rrf_merge():
    fused = rrf_fuse(["a", "b", "c"], ["b", "a", "d"])
    assert fused[0] in {"a", "b"}
    assert set(fused) >= {"a", "b"}
