"""Reliability: retries + circuit breaker + no double-post (M9)."""

from __future__ import annotations

import pytest

from reliability.resilience import CircuitOpen, ResilientCaller


@pytest.mark.asyncio
async def test_retry_then_success():
    caller = ResilientCaller(max_retries=2, timeout_s=1.0)
    calls = {"n": 0}

    async def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("transient")
        return "ok"

    assert await caller.call(flaky, op="flaky") == "ok"
    assert calls["n"] == 3


@pytest.mark.asyncio
async def test_circuit_opens_and_blocks():
    caller = ResilientCaller(max_retries=0, timeout_s=1.0)
    caller.breaker.failure_threshold = 2

    async def always_fail():
        raise RuntimeError("down")

    with pytest.raises(RuntimeError):
        await caller.call(always_fail, op="x")
    with pytest.raises(RuntimeError):
        await caller.call(always_fail, op="x")
    with pytest.raises(CircuitOpen):
        await caller.call(always_fail, op="x")


@pytest.mark.asyncio
async def test_fault_injection_does_not_double_post():
    caller = ResilientCaller()
    posts = {"n": 0}

    async def post():
        posts["n"] += 1
        return {"ok": True}

    r1 = await caller.post_once(post, idempotency_key="rev-9")
    r2 = await caller.post_once(post, idempotency_key="rev-9")
    assert r1 == {"ok": True}
    assert r2 is None
    assert posts["n"] == 1
