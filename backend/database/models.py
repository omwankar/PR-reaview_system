"""SQLAlchemy models + session factory for Supabase Postgres (or sqlite in tests)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from core.config import get_settings


class Base(DeclarativeBase):
    pass


class AgentEventRow(Base):
    __tablename__ = "agent_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    review_id: Mapped[str] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(64))
    agent_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CodeChunkRow(Base):
    __tablename__ = "code_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    repo: Mapped[str] = mapped_column(String(256), index=True)
    path: Mapped[str] = mapped_column(String(512))
    start_line: Mapped[int] = mapped_column(Integer)
    end_line: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    # Stored as JSON list for sqlite tests; pgvector in production migration.
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)


class ReviewRecordRow(Base):
    __tablename__ = "pr_review_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    review_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    repo: Mapped[str] = mapped_column(String(256))
    pr_number: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(32))
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    findings: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), default="open")


class HitlFeedbackRow(Base):
    __tablename__ = "hitl_feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    review_id: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(32))
    evidence: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _engine_kwargs(db_url: str) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"future": True}
    if "asyncpg" in db_url:
        kwargs["pool_pre_ping"] = True
        kwargs["connect_args"] = {"statement_cache_size": 0}
    return kwargs


def reset_engine() -> None:
    global _engine, _session_factory
    _engine = None
    _session_factory = None


def get_engine(url: str | None = None):
    global _engine, _session_factory
    settings = get_settings()
    db_url = url or settings.async_database_url()
    if _engine is None or url is not None:
        _engine = create_async_engine(db_url, **_engine_kwargs(db_url))
        _session_factory = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


def get_session_factory(url: str | None = None) -> async_sessionmaker[AsyncSession]:
    get_engine(url)
    assert _session_factory is not None
    return _session_factory


async def init_db(url: str | None = None) -> None:
    engine = get_engine(url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class EventSink:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._sf = session_factory

    async def insert_event(self, event: Any) -> None:
        async with self._sf() as session:
            row = AgentEventRow(
                id=event.id,
                review_id=event.review_id,
                event_type=event.event_type,
                agent_type=event.agent_type,
                payload=event.payload,
                cost_usd=event.cost_usd,
                ts=event.ts,
            )
            session.add(row)
            await session.commit()

    async def events_for_review(self, review_id: str) -> list[AgentEventRow]:
        async with self._sf() as session:
            result = await session.execute(
                select(AgentEventRow)
                .where(AgentEventRow.review_id == review_id)
                .order_by(AgentEventRow.ts.asc())
            )
            return list(result.scalars().all())


async def emit_agent_event(
    session: AsyncSession,
    *,
    review_id: str,
    event_type: str,
    agent_type: str | None = None,
    payload: dict[str, Any] | None = None,
    cost_usd: float = 0.0,
) -> AgentEventRow:
    row = AgentEventRow(
        id=str(uuid4()),
        review_id=review_id,
        event_type=event_type,
        agent_type=agent_type,
        payload=payload or {},
        cost_usd=cost_usd,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def try_enable_pgvector(session: AsyncSession) -> bool:
    try:
        await session.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await session.commit()
        return True
    except Exception:  # noqa: BLE001
        await session.rollback()
        return False
