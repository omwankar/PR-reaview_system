"""Webhook HMAC + idempotency + enqueue tests (M2)."""

from __future__ import annotations

import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from api.app import app
from job_queue.queue import get_queue
from webhook_receiver.router import get_idempotency_store


def _sign(secret: str, body: bytes) -> str:
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


@pytest.fixture(autouse=True)
async def _reset():
    get_queue().clear()
    await get_idempotency_store().clear()
    yield
    get_queue().clear()
    await get_idempotency_store().clear()


def test_forged_signature_rejected():
    client = TestClient(app)
    body = json.dumps({"action": "opened"}).encode()
    r = client.post(
        "/webhooks/github",
        content=body,
        headers={
            "X-Hub-Signature-256": "sha256=deadbeef",
            "X-GitHub-Delivery": "d1",
            "Content-Type": "application/json",
        },
    )
    assert r.status_code == 401
    assert get_queue().count("run_review") == 0


def test_valid_enqueues_once_and_duplicate_acks():
    client = TestClient(app)
    secret = "dev-webhook-secret"
    payload = {
        "action": "opened",
        "pull_request": {"number": 7, "title": "x", "diff_url": "http://x"},
        "repository": {"full_name": "acme/demo"},
    }
    body = json.dumps(payload).encode()
    headers = {
        "X-Hub-Signature-256": _sign(secret, body),
        "X-GitHub-Delivery": "delivery-abc",
        "X-GitHub-Event": "pull_request",
        "Content-Type": "application/json",
    }
    r1 = client.post("/webhooks/github", content=body, headers=headers)
    assert r1.status_code == 200
    assert get_queue().count("run_review") == 1

    r2 = client.post("/webhooks/github", content=body, headers=headers)
    assert r2.status_code == 200
    assert r2.json().get("duplicate") is True
    assert get_queue().count("run_review") == 1
