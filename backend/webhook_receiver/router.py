from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Header, HTTPException, Request, Response

from core.config import get_settings
from job_queue.queue import enqueue_review_job
from reliability.idempotency import IdempotencyStore
from webhook_receiver.hmac_verify import verify_signature

router = APIRouter(tags=["webhook"])
_idempotency = IdempotencyStore()


def get_idempotency_store() -> IdempotencyStore:
    return _idempotency


@router.post("/webhooks/github")
async def github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
) -> Response:
    body = await request.body()
    settings = get_settings()
    if not verify_signature(
        secret=settings.github_webhook_secret,
        body=body,
        signature_header=x_hub_signature_256,
    ):
        raise HTTPException(status_code=401, detail="invalid signature")

    if not x_github_delivery:
        raise HTTPException(status_code=400, detail="missing X-GitHub-Delivery")

    if await _idempotency.seen_before(x_github_delivery):
        return Response(status_code=200, content='{"ok":true,"duplicate":true}')

    try:
        payload: dict[str, Any] = json.loads(body.decode("utf-8") or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="invalid json") from exc

    pr = payload.get("pull_request") or {}
    repo = (payload.get("repository") or {}).get("full_name", "unknown/unknown")
    review_id = str(uuid4())

    # Ingress invariant: enqueue only — never run LLM inline.
    await enqueue_review_job(
        review_id=review_id,
        delivery_id=x_github_delivery,
        event=x_github_event or "pull_request",
        repo=repo,
        pr_number=pr.get("number"),
        action=payload.get("action"),
        diff_url=pr.get("diff_url"),
        title=pr.get("title"),
    )
    return Response(
        status_code=200,
        content=json.dumps({"ok": True, "review_id": review_id}),
        media_type="application/json",
    )
