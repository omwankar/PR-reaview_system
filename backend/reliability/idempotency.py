"""Idempotency store keyed by X-GitHub-Delivery UUID."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field


@dataclass
class IdempotencyStore:
    _seen: set[str] = field(default_factory=set)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    async def seen_before(self, delivery_id: str) -> bool:
        async with self._lock:
            if delivery_id in self._seen:
                return True
            self._seen.add(delivery_id)
            return False

    async def clear(self) -> None:
        async with self._lock:
            self._seen.clear()
