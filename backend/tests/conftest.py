"""Pytest helpers — keep CI on stub specialists, never live provider calls."""

from __future__ import annotations

import os

os.environ["LLM_MODE"] = "stub"
os.environ["ENABLE_BACKGROUND_WORKER"] = "0"
os.environ["SUPABASE_DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

import pytest

from core.config import get_settings
from core.runtime import reset_runtime
from database.models import reset_engine
from hitl.service import reset_hitl
from job_queue.queue import get_queue


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def _isolate_runtime():
    get_settings.cache_clear()
    reset_engine()
    reset_runtime()
    reset_hitl()
    get_queue().clear()
    yield
    get_queue().clear()
    reset_runtime()
    reset_hitl()
    reset_engine()
    get_settings.cache_clear()
