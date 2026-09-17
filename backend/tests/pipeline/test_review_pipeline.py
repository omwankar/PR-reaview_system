"""Stub review pipeline stores reviews without live providers."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.app import app
from core.runtime import get_runtime
from pipeline.service import run_review_pipeline


@pytest.mark.asyncio
async def test_stub_pipeline_grounds_and_stores_review():
    result = await run_review_pipeline(
        {
            "review_id": "pipe-1",
            "repo": "acme/demo",
            "pr_number": 3,
            "diff": "diff --git a/auth.py b/auth.py\n+++ b/auth.py\n+password = request.GET['p']\n",
        }
    )
    assert result["review_id"] == "pipe-1"
    assert result["status"] == "completed"
    assert result["llm_mode"] == "stub"
    assert result["findings"]
    assert get_runtime().reviews["pipe-1"]["review_id"] == "pipe-1"


def test_ready_reports_stub_in_tests():
    client = TestClient(app)
    r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ready"
    assert body["llm_mode"] == "stub"
    assert body["background_worker"] is False
