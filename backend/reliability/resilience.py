"""Outbound call resilience: timeout + retry + circuit breaker."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TypeVar

T = TypeVar("T")


class CircuitOpen(Exception):
    pass


@dataclass
class CircuitBreaker:
    failure_threshold: int = 3
    recovery_timeout_s: float = 30.0
    failures: int = 0
    opened_at: float | None = None

    def allow(self) -> bool:
        if self.opened_at is None:
            return True
        if time.monotonic() - self.opened_at >= self.recovery_timeout_s:
            self.opened_at = None
            self.failures = 0
            return True
        return False

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.opened_at = time.monotonic()


@dataclass
class ResilientCaller:
    breaker: CircuitBreaker = field(default_factory=CircuitBreaker)
    max_retries: int = 2
    timeout_s: float = 10.0
    _post_log: list[dict] = field(default_factory=list)

    async def call(self, fn: Callable[[], Awaitable[T]], *, op: str = "call") -> T:
        if not self.breaker.allow():
            raise CircuitOpen(f"circuit open for {op}")
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                result = await asyncio.wait_for(fn(), timeout=self.timeout_s)
                self.breaker.record_success()
                return result
            except Exception as exc:  # noqa: BLE001 — intentional resilience boundary
                last_exc = exc
                self.breaker.record_failure()
                if attempt < self.max_retries and self.breaker.allow():
                    await asyncio.sleep(0.05 * (attempt + 1))
                    continue
                raise
        assert last_exc is not None
        raise last_exc

    async def post_once(
        self,
        fn: Callable[[], Awaitable[T]],
        *,
        idempotency_key: str,
    ) -> T | None:
        """Ensure fault injection cannot double-post the same review."""
        if any(p["key"] == idempotency_key for p in self._post_log):
            return None
        result = await self.call(fn, op=f"post:{idempotency_key}")
        self._post_log.append({"key": idempotency_key, "result": result})
        return result
