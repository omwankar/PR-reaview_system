from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


@dataclass
class AgentEvent:
    id: str
    review_id: str
    event_type: str
    agent_type: str | None
    payload: dict[str, Any]
    cost_usd: float
    ts: datetime


@dataclass
class EventEmitter:
    """In-memory + optional DB sink for agent_events spine."""

    _store: list[AgentEvent] = field(default_factory=list)
    _sink: Any = None
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    def bind_sink(self, sink: Any) -> None:
        self._sink = sink

    async def emit(
        self,
        *,
        review_id: str,
        event_type: str,
        agent_type: str | None = None,
        payload: dict[str, Any] | None = None,
        cost_usd: float = 0.0,
    ) -> AgentEvent:
        event = AgentEvent(
            id=str(uuid4()),
            review_id=review_id,
            event_type=event_type,
            agent_type=agent_type,
            payload=payload or {},
            cost_usd=cost_usd,
            ts=datetime.now(timezone.utc),
        )
        async with self._lock:
            self._store.append(event)
        if self._sink is not None:
            await self._sink.insert_event(event)
        return event

    def by_review(self, review_id: str) -> list[AgentEvent]:
        return sorted(
            (e for e in self._store if e.review_id == review_id),
            key=lambda e: e.ts,
        )

    async def history(self, review_id: str) -> list[dict[str, Any]]:
        if self._sink is not None:
            rows = await self._sink.events_for_review(review_id)
            if rows:
                return [
                    {
                        "id": r.id,
                        "review_id": r.review_id,
                        "event_type": r.event_type,
                        "agent_type": r.agent_type,
                        "payload": r.payload,
                        "cost_usd": r.cost_usd,
                        "ts": r.ts.isoformat() if r.ts else "",
                    }
                    for r in rows
                ]
        return [
            {
                "id": e.id,
                "review_id": e.review_id,
                "event_type": e.event_type,
                "agent_type": e.agent_type,
                "payload": e.payload,
                "cost_usd": e.cost_usd,
                "ts": e.ts.isoformat(),
            }
            for e in self.by_review(review_id)
        ]

    def clear(self) -> None:
        self._store.clear()
