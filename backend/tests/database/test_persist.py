"""SQLite persistence for reviews (M4 spine used by dashboard)."""

from __future__ import annotations

import pytest

from database.models import init_db, reset_engine
from database.persist import get_review, list_reviews, upsert_review


@pytest.mark.asyncio
async def test_upsert_and_list_review(tmp_path, monkeypatch):
    url = f"sqlite+aiosqlite:///{tmp_path / 'spine.db'}"
    monkeypatch.setenv("SUPABASE_DATABASE_URL", url)
    from core.config import get_settings

    get_settings.cache_clear()
    reset_engine()
    await init_db(url)

    monkeypatch.setattr("database.persist.persist_enabled", lambda: True)
    await upsert_review(
        {
            "review_id": "rev-db-1",
            "repo": "acme/demo",
            "pr_number": 9,
            "decision": "approval_queue",
            "overall_confidence": 0.4,
            "findings": [],
            "status": "open",
        }
    )
    rows = await list_reviews()
    assert any(r["review_id"] == "rev-db-1" for r in rows)
    one = await get_review("rev-db-1")
    assert one is not None
    assert one["repo"] == "acme/demo"
    get_settings.cache_clear()
    reset_engine()
