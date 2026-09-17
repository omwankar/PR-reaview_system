"""ARQ worker settings — used when Redis is available; tests use InMemoryQueue."""

from __future__ import annotations

import asyncio
from typing import Any

from core.config import get_settings
from job_queue.queue import get_queue


async def run_review(ctx: dict[str, Any], **payload: Any) -> dict[str, Any]:
    from pipeline.service import run_review_pipeline

    return await run_review_pipeline(payload)


async def worker_loop(stop: asyncio.Event, *, poll_s: float = 0.25) -> None:
    while not stop.is_set():
        job = get_queue().pop_next()
        if job is None:
            try:
                await asyncio.wait_for(stop.wait(), timeout=poll_s)
            except TimeoutError:
                continue
            continue
        try:
            await run_review({}, **job.payload)
        except Exception:  # noqa: BLE001 — keep draining the queue
            continue


class WorkerSettings:
    functions = [run_review]
    redis_settings = None  # set at runtime from REDIS_URL when deploying

    @staticmethod
    def on_startup(ctx: dict[str, Any]) -> None:
        settings = get_settings()
        ctx["settings"] = settings
