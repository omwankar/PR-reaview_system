"""Persist reviews, chunks, and HITL feedback to Supabase Postgres."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_settings
from database.models import CodeChunkRow, HitlFeedbackRow, ReviewRecordRow, get_session_factory


def persist_enabled() -> bool:
    return get_settings().database_persist_enabled()


async def ping() -> bool:
    if not persist_enabled():
        return False
    try:
        sf = get_session_factory()
        async with sf() as session:
            await session.execute(select(1))
        return True
    except Exception:  # noqa: BLE001
        return False


async def upsert_review(review: dict[str, Any]) -> None:
    if not persist_enabled():
        return
    sf = get_session_factory()
    async with sf() as session:
        row = await _get_review_row(session, str(review["review_id"]))
        if row is None:
            row = ReviewRecordRow(
                id=str(uuid4()),
                review_id=str(review["review_id"]),
                repo=str(review.get("repo") or "unknown/unknown"),
                pr_number=int(review.get("pr_number") or 0),
                decision=str(review.get("decision") or "approval_queue"),
                overall_confidence=float(review.get("overall_confidence") or 0.0),
                findings=list(review.get("findings") or []),
                status=str(review.get("status") or "open"),
            )
            session.add(row)
        else:
            row.repo = str(review.get("repo") or row.repo)
            row.pr_number = int(review.get("pr_number") or row.pr_number)
            row.decision = str(review.get("decision") or row.decision)
            row.overall_confidence = float(
                review.get("overall_confidence") if review.get("overall_confidence") is not None else row.overall_confidence
            )
            row.findings = list(review.get("findings") or row.findings)
            row.status = str(review.get("status") or row.status)
        await session.commit()


async def list_reviews() -> list[dict[str, Any]]:
    if not persist_enabled():
        return []
    sf = get_session_factory()
    async with sf() as session:
        result = await session.execute(select(ReviewRecordRow).order_by(ReviewRecordRow.repo.asc()))
        return [_review_to_dict(row) for row in result.scalars().all()]


async def get_review(review_id: str) -> dict[str, Any] | None:
    if not persist_enabled():
        return None
    sf = get_session_factory()
    async with sf() as session:
        row = await _get_review_row(session, review_id)
        return None if row is None else _review_to_dict(row)


async def save_chunk(
    *,
    chunk_id: str,
    repo: str,
    path: str,
    start_line: int,
    end_line: int,
    content: str,
    embedding: list[float] | None,
) -> None:
    if not persist_enabled():
        return
    sf = get_session_factory()
    async with sf() as session:
        session.add(
            CodeChunkRow(
                id=chunk_id,
                repo=repo,
                path=path,
                start_line=start_line,
                end_line=end_line,
                content=content,
                embedding=embedding,
            )
        )
        await session.commit()


async def list_chunks(*, repo: str | None = None) -> list[CodeChunkRow]:
    if not persist_enabled():
        return []
    sf = get_session_factory()
    async with sf() as session:
        stmt = select(CodeChunkRow)
        if repo:
            stmt = stmt.where(CodeChunkRow.repo == repo)
        result = await session.execute(stmt)
        return list(result.scalars().all())


async def save_hitl_feedback(*, feedback_id: str, review_id: str, action: str, evidence: str) -> None:
    if not persist_enabled():
        return
    sf = get_session_factory()
    async with sf() as session:
        session.add(
            HitlFeedbackRow(
                id=feedback_id,
                review_id=review_id,
                action=action,
                evidence=evidence,
            )
        )
        await session.commit()


async def update_review_status(review_id: str, status: str) -> None:
    if not persist_enabled():
        return
    sf = get_session_factory()
    async with sf() as session:
        row = await _get_review_row(session, review_id)
        if row is None:
            return
        row.status = status
        await session.commit()


async def _get_review_row(session: AsyncSession, review_id: str) -> ReviewRecordRow | None:
    result = await session.execute(
        select(ReviewRecordRow).where(ReviewRecordRow.review_id == review_id)
    )
    return result.scalar_one_or_none()


def _review_to_dict(row: ReviewRecordRow) -> dict[str, Any]:
    return {
        "review_id": row.review_id,
        "repo": row.repo,
        "pr_number": row.pr_number,
        "decision": row.decision,
        "overall_confidence": row.overall_confidence,
        "findings": row.findings or [],
        "status": row.status,
        "posted": row.status == "posted",
    }
