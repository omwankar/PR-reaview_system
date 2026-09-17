"""End-to-end review: retrieve → specialist fan-out → HITL / dry-run post."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import httpx

from agents.aggregator import aggregate
from core.config import get_settings
from core.runtime import AppRuntime, get_runtime
from database.persist import save_chunk, upsert_review
from hitl.service import get_hitl
from integrations.github import GitHubPoster
from llm.groq_client import make_specialist_llm
from memory.chunker import chunk_diff
from memory.google_embedder import GoogleEmbedder
from memory.retriever import fake_embed
from models.findings import Finding, Review, ReviewDecision
from orchestrator.engine import LangGraphWorkflowEngine


async def fetch_diff(payload: dict[str, Any]) -> str:
    if payload.get("diff"):
        return str(payload["diff"])
    url = payload.get("diff_url")
    if not url:
        return ""
    settings = get_settings()
    headers: dict[str, str] = {"Accept": "application/vnd.github.v3.diff"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        response = await client.get(str(url), headers=headers)
        response.raise_for_status()
        return response.text


async def _embed_text(text: str, *, live: bool) -> list[float]:
    if live:
        try:
            return await GoogleEmbedder().embed(text)
        except Exception:  # noqa: BLE001 — FTS still grounds if embeddings fail
            return fake_embed(text)
    return fake_embed(text)


async def ground_context(
    *,
    repo: str,
    diff: str,
    extra_context: list[str] | None = None,
    runtime: AppRuntime | None = None,
) -> list[str]:
    settings = get_settings()
    rt = runtime or get_runtime()
    live = settings.live_embeddings_enabled()
    chunks = chunk_diff(diff)
    for chunk in chunks:
        embedding = await _embed_text(chunk.content, live=live)
        chunk = rt.retriever.ingest(
            repo=repo,
            path=chunk.path,
            start_line=chunk.start_line,
            end_line=chunk.end_line,
            content=chunk.content,
            embedding=embedding,
        )
        try:
            await save_chunk(
                chunk_id=chunk.id,
                repo=repo,
                path=chunk.path,
                start_line=chunk.start_line,
                end_line=chunk.end_line,
                content=chunk.content,
                embedding=chunk.embedding,
            )
        except Exception:  # noqa: BLE001 — review still proceeds if DB write fails
            pass
    query = diff[:2000] or "pull request review"
    qvec = await _embed_text(query, live=live)
    retrieved = rt.retriever.retrieve(query, top_k=8, query_embedding=qvec)
    context = [
        f"{c.path}:{c.start_line}-{c.end_line}\n{c.content}" for c in retrieved.chunks
    ]
    for extra in extra_context or []:
        if extra and extra not in context:
            context.append(extra)
    if not context and chunks:
        context = [c.content for c in chunks[:8]]
    return context


def _serialize_review(review, *, status: str, llm_mode: str) -> dict[str, Any]:
    data = review.model_dump(mode="json")
    data["status"] = status
    data["llm_mode"] = llm_mode
    return data


async def _store_review(rt: AppRuntime, data: dict[str, Any]) -> dict[str, Any]:
    rt.reviews[data["review_id"]] = data
    try:
        await upsert_review(data)
    except Exception:  # noqa: BLE001
        await rt.events.emit(
            review_id=str(data.get("review_id") or "unknown"),
            event_type="pipeline.db_error",
            payload={"op": "upsert_review"},
        )
    return data


async def run_review_pipeline(
    payload: dict[str, Any],
    *,
    runtime: AppRuntime | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    rt = runtime or get_runtime()
    review_id = str(payload.get("review_id") or uuid4())
    repo = str(payload.get("repo") or "unknown/unknown")
    pr_number = int(payload.get("pr_number") or 0)
    live = settings.live_llm_enabled()
    llm_mode = "live" if live else "stub"

    await rt.events.emit(
        review_id=review_id,
        event_type="pipeline.start",
        payload={"repo": repo, "pr_number": pr_number, "llm_mode": llm_mode},
    )

    try:
        diff = await fetch_diff(payload)
    except Exception as exc:  # noqa: BLE001
        await rt.events.emit(
            review_id=review_id,
            event_type="pipeline.error",
            payload={"reason": "diff_fetch_failed", "error": str(exc)[:300]},
        )
        failed = {
            "review_id": review_id,
            "repo": repo,
            "pr_number": pr_number,
            "findings": [],
            "overall_confidence": 0.0,
            "decision": "escalate",
            "posted": False,
            "status": "error",
            "llm_mode": llm_mode,
            "error": "diff_fetch_failed",
        }
        return await _store_review(rt, failed)

    extra = payload.get("context")
    extra_list = extra if isinstance(extra, list) else None
    context = await ground_context(
        repo=repo, diff=diff, extra_context=extra_list, runtime=rt
    )
    if not context:
        await rt.events.emit(
            review_id=review_id,
            event_type="escalation",
            payload={"reason": "empty_retrieval_context"},
        )
        empty = {
            "review_id": review_id,
            "repo": repo,
            "pr_number": pr_number,
            "findings": [],
            "overall_confidence": 0.0,
            "decision": "escalate",
            "posted": False,
            "status": "escalated",
            "llm_mode": llm_mode,
        }
        await _store_review(rt, empty)
        empty_review = Review(
            review_id=review_id,
            repo=repo,
            pr_number=pr_number or 1,
            findings=[],
            overall_confidence=0.0,
            decision=ReviewDecision.ESCALATE,
            posted=False,
        )
        get_hitl().enqueue_from_review(empty_review)
        return empty

    llm_callable = make_specialist_llm(events=rt.events) if live else None
    engine = LangGraphWorkflowEngine(
        llm_callable=llm_callable,
        budget=rt.budget,
        events=rt.events,
    )
    try:
        state = await engine.run(
            review_id,
            {
                "repo": repo,
                "pr_number": pr_number or 1,
                "diff": diff,
                "context": context,
            },
        )
    except Exception as exc:  # noqa: BLE001
        await rt.events.emit(
            review_id=review_id,
            event_type="pipeline.error",
            payload={"reason": "workflow_failed", "error": str(exc)[:300]},
        )
        failed = {
            "review_id": review_id,
            "repo": repo,
            "pr_number": pr_number,
            "findings": [],
            "overall_confidence": 0.0,
            "decision": "escalate",
            "posted": False,
            "status": "error",
            "llm_mode": llm_mode,
            "error": "workflow_failed",
        }
        return await _store_review(rt, failed)
    if state.status == "crashed":
        failed = {
            "review_id": review_id,
            "repo": repo,
            "pr_number": pr_number,
            "findings": [],
            "overall_confidence": 0.0,
            "decision": "escalate",
            "posted": False,
            "status": "error",
            "llm_mode": llm_mode,
            "error": state.error,
        }
        return await _store_review(rt, failed)
    findings = [Finding.model_validate(f) for f in state.findings]
    review = aggregate(
        review_id=review_id,
        repo=repo,
        pr_number=pr_number or 1,
        buckets=[findings],
    )
    get_hitl().enqueue_from_review(review)
    poster = GitHubPoster(dry_run=settings.github_dry_run)
    post = await poster.post_review(review)
    review.posted = bool(post.get("posted"))
    stored = _serialize_review(review, status=state.status, llm_mode=llm_mode)
    stored["post"] = {k: post.get(k) for k in ("posted", "dry_run", "reason") if k in post}
    await rt.events.emit(
        review_id=review_id,
        event_type="pipeline.end",
        payload={
            "decision": review.decision.value,
            "findings": len(review.findings),
            "posted": review.posted,
        },
    )
    return await _store_review(rt, stored)
