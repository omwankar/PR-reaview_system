from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from core.config import get_settings
from core.runtime import get_runtime
from database.persist import get_review as db_get_review
from database.persist import list_reviews as db_list_reviews
from database.persist import persist_enabled
from hitl.service import get_hitl
from pipeline.service import run_review_pipeline

router = APIRouter(tags=["dashboard"])


class RunReviewBody(BaseModel):
    repo: str = "acme/demo"
    pr_number: int = 1
    diff: str = Field(min_length=1)
    context: list[str] | None = None
    review_id: str | None = None


def store_review(review: dict) -> None:
    get_runtime().reviews[review["review_id"]] = review


def get_event_emitter():
    return get_runtime().events


def _authorize(x_internal_token: str | None) -> None:
    settings = get_settings()
    expected = settings.internal_api_token.strip()
    if settings.app_env.strip().lower() == "production" and expected:
        if x_internal_token != expected:
            raise HTTPException(status_code=401, detail="unauthorized")


@router.get("/reviews")
async def list_reviews() -> list[dict]:
    if persist_enabled():
        rows = await db_list_reviews()
        if rows:
            return rows
    return list(get_runtime().reviews.values())


@router.get("/reviews/{review_id}")
async def get_review(review_id: str) -> dict:
    if persist_enabled():
        row = await db_get_review(review_id)
        if row is not None:
            return row
    reviews = get_runtime().reviews
    if review_id not in reviews:
        raise HTTPException(404, "not found")
    return reviews[review_id]


@router.post("/reviews/run")
async def run_review(
    body: RunReviewBody,
    x_internal_token: str | None = Header(default=None),
) -> dict:
    _authorize(x_internal_token)
    payload = body.model_dump()
    if not payload.get("review_id"):
        payload.pop("review_id", None)
    return await run_review_pipeline(payload)


@router.get("/trace/{review_id}")
async def trace(review_id: str) -> list[dict]:
    return await get_runtime().events.history(review_id)


@router.get("/economics")
async def economics() -> dict:
    settings = get_settings()
    rt = get_runtime()
    return {
        "day_spend_usd": rt.budget.day_spend(),
        "daily_cap_usd": rt.budget.daily_cap_usd,
        "hitl_pending": len(get_hitl().pending()),
        "reviews": len(rt.reviews),
        "llm_mode": "live" if settings.live_llm_enabled() else "stub",
        "groq_configured": bool(settings.groq_api_key),
        "google_configured": bool(settings.google_api_key),
        "supabase_configured": settings.database_persist_enabled(),
        "supabase_ok": bool(rt.db.get("ok")),
    }
