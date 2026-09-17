from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database.persist import save_hitl_feedback, update_review_status
from hitl.service import get_hitl

router = APIRouter(tags=["hitl"])


class DisputeBody(BaseModel):
    evidence: str = Field(min_length=1)


@router.get("/hitl/queue")
async def hitl_queue() -> list[dict]:
    items = get_hitl().pending()
    return [
        {
            "review_id": i.review_id,
            "queue": i.queue,
            "status": i.status,
            "decision": i.review.decision.value,
            "overall_confidence": i.review.overall_confidence,
            "findings": [f.model_dump(mode="json") for f in i.review.findings],
        }
        for i in items
    ]


@router.post("/hitl/{review_id}/approve")
async def approve(review_id: str) -> dict:
    try:
        item = get_hitl().approve(review_id)
    except KeyError as exc:
        raise HTTPException(404, "not found") from exc
    await update_review_status(review_id, item.status)
    return {"review_id": review_id, "status": item.status}


@router.post("/hitl/{review_id}/reject")
async def reject(review_id: str) -> dict:
    try:
        item = get_hitl().reject(review_id)
    except KeyError as exc:
        raise HTTPException(404, "not found") from exc
    await update_review_status(review_id, item.status)
    return {"review_id": review_id, "status": item.status}


@router.post("/hitl/{review_id}/dispute")
async def dispute(review_id: str, body: DisputeBody) -> dict:
    try:
        fb = get_hitl().dispute(review_id, body.evidence)
    except KeyError as exc:
        raise HTTPException(404, "not found") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    await save_hitl_feedback(
        feedback_id=fb.id, review_id=review_id, action=fb.action, evidence=fb.evidence
    )
    await update_review_status(review_id, "disputed")
    return {"id": fb.id, "review_id": review_id, "action": fb.action, "evidence": fb.evidence}
