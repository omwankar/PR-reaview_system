"""Connect runtime stores to the Supabase Postgres spine."""

from __future__ import annotations

from typing import Any

from core.config import get_settings
from core.runtime import AppRuntime
from database.models import EventSink, get_session_factory, init_db, try_enable_pgvector
from database.persist import list_chunks, list_reviews, persist_enabled, ping
from hitl.service import get_hitl
from models.findings import Finding, Review, ReviewDecision


async def connect_database(runtime: AppRuntime) -> dict[str, Any]:
    settings = get_settings()
    info: dict[str, Any] = {
        "configured": persist_enabled(),
        "ok": False,
        "url_host": _host_hint(settings.supabase_database_url),
        "project": settings.supabase_url,
    }
    if not persist_enabled():
        info["reason"] = "sqlite_or_unset"
        return info
    try:
        await init_db()
        sf = get_session_factory()
        async with sf() as session:
            await try_enable_pgvector(session)
        runtime.events.bind_sink(EventSink(sf))
        await hydrate_runtime(runtime)
        info["ok"] = await ping()
    except Exception as exc:  # noqa: BLE001
        info["ok"] = False
        info["reason"] = str(exc)[:200]
    return info


async def hydrate_runtime(runtime: AppRuntime) -> None:
    for row in await list_chunks():
        runtime.retriever.ingest(
            repo=row.repo,
            path=row.path,
            start_line=row.start_line,
            end_line=row.end_line,
            content=row.content,
            embedding=row.embedding,
            chunk_id=row.id,
        )
    hitl = get_hitl()
    for data in await list_reviews():
        runtime.reviews[data["review_id"]] = data
        if data.get("decision") in {"approval_queue", "escalate"} and data.get("status") in {
            "open",
            "escalated",
            "completed",
        }:
            try:
                findings = [Finding.model_validate(f) for f in data.get("findings") or []]
                review = Review(
                    review_id=data["review_id"],
                    repo=data["repo"],
                    pr_number=int(data.get("pr_number") or 1),
                    findings=findings,
                    overall_confidence=float(data.get("overall_confidence") or 0.0),
                    decision=ReviewDecision(data["decision"]),
                    posted=bool(data.get("posted")),
                )
                hitl.enqueue_from_review(review)
            except Exception:  # noqa: BLE001 — skip corrupt rows
                continue


def _host_hint(url: str) -> str:
    raw = url.split("@")[-1] if "@" in url else url
    return raw.split("/")[0].split("?")[0]
