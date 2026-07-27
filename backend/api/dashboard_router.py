from __future__ import annotations

from fastapi import APIRouter, HTTPException

from economics.budget_guard import BudgetGuard
from hitl.service import get_hitl
from observability.events import EventEmitter

router = APIRouter(tags=["dashboard"])

# Shared in-process stores for demo / tests — swap for DB queries in production.
_reviews: dict[str, dict] = {}
_events = EventEmitter()
_budget = BudgetGuard()


def store_review(review: dict) -> None:
    _reviews[review["review_id"]] = review


def get_event_emitter() -> EventEmitter:
    return _events


@router.get("/reviews")
async def list_reviews() -> list[dict]:
    return list(_reviews.values())


@router.get("/reviews/{review_id}")
async def get_review(review_id: str) -> dict:
    if review_id not in _reviews:
        raise HTTPException(404, "not found")
    return _reviews[review_id]


@router.get("/trace/{review_id}")
async def trace(review_id: str) -> list[dict]:
    events = _events.by_review(review_id)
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
        for e in events
    ]


@router.get("/economics")
async def economics() -> dict:
    return {
        "day_spend_usd": _budget.day_spend(),
        "daily_cap_usd": _budget.daily_cap_usd,
        "hitl_pending": len(get_hitl().pending()),
        "reviews": len(_reviews),
    }
