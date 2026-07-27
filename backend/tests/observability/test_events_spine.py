"""agent_events spine (M4)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from database.models import AgentEventRow, emit_agent_event, get_session_factory, init_db


@pytest.mark.asyncio
async def test_event_insert_and_select_by_review_ordered(tmp_path):
    url = f"sqlite+aiosqlite:///{tmp_path / 'events.db'}"
    import database.models as dm

    dm._engine = None
    dm._session_factory = None
    await init_db(url)
    sf = get_session_factory(url)

    async with sf() as session:
        await emit_agent_event(
            session, review_id="r1", event_type="span.start", agent_type="security"
        )
        await emit_agent_event(
            session, review_id="r1", event_type="llm.call", agent_type="security", cost_usd=0.01
        )
        await emit_agent_event(
            session, review_id="r1", event_type="span.end", agent_type="security"
        )
        result = await session.execute(
            select(AgentEventRow)
            .where(AgentEventRow.review_id == "r1")
            .order_by(AgentEventRow.ts.asc())
        )
        rows = list(result.scalars().all())

    assert [r.event_type for r in rows] == ["span.start", "llm.call", "span.end"]
