"""ARQ worker settings — used when Redis is available; tests use InMemoryQueue."""

from __future__ import annotations

from typing import Any

from core.config import get_settings


async def run_review(ctx: dict[str, Any], **payload: Any) -> dict[str, Any]:
    from orchestrator.engine import LangGraphWorkflowEngine

    engine = LangGraphWorkflowEngine()
    review_id = payload.get("review_id") or payload.get("delivery_id")
    state = await engine.run(str(review_id), payload)
    return state.model_dump()


class WorkerSettings:
    functions = [run_review]
    redis_settings = None  # set at runtime from REDIS_URL when deploying

    @staticmethod
    def on_startup(ctx: dict[str, Any]) -> None:
        settings = get_settings()
        ctx["settings"] = settings
