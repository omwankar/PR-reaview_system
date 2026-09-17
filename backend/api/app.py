"""FastAPI application — webhook ingress + HITL + dashboard APIs."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.dashboard_router import router as dashboard_router
from api.hitl_router import router as hitl_router
from core.config import get_settings
from core.runtime import get_runtime
from database.connect import connect_database
from job_queue.worker import worker_loop
from webhook_receiver.router import router as webhook_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    runtime = get_runtime()
    runtime.db = await connect_database(runtime)
    stop = asyncio.Event()
    task: asyncio.Task[None] | None = None
    if settings.enable_background_worker:
        task = asyncio.create_task(worker_loop(stop), name="review-worker")
    try:
        yield
    finally:
        stop.set()
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass


app = FastAPI(title="ai-pr-review-agent", version="0.1.0", lifespan=lifespan)
_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origin_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(webhook_router)
app.include_router(hitl_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def ready() -> dict[str, object]:
    settings = get_settings()
    live = settings.live_llm_enabled()
    return {
        "status": "ready",
        "app_env": settings.app_env,
        "llm_mode": "live" if live else "stub",
        "providers": {
            "groq": bool(settings.groq_api_key) and live,
            "google_embeddings": settings.live_embeddings_enabled(),
        },
        "github_dry_run": settings.github_dry_run,
        "background_worker": settings.enable_background_worker,
        "model": settings.groq_model if live else None,
        "embedding_model": settings.embedding_model if settings.live_embeddings_enabled() else None,
        "supabase": get_runtime().db,
    }
