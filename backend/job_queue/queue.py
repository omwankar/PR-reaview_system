from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4


@dataclass
class JobRecord:
    job_id: str
    name: str
    payload: dict[str, Any]


@dataclass
class InMemoryQueue:
    """ARQ-compatible enqueue surface for tests / local without Redis."""

    jobs: list[JobRecord] = field(default_factory=list)

    def pop_next(self) -> JobRecord | None:
        if not self.jobs:
            return None
        return self.jobs.pop(0)

    async def enqueue(self, name: str, **payload: Any) -> JobRecord:
        job = JobRecord(job_id=str(uuid4()), name=name, payload=payload)
        self.jobs.append(job)
        return job

    def count(self, name: str | None = None) -> int:
        if name is None:
            return len(self.jobs)
        return sum(1 for j in self.jobs if j.name == name)

    def clear(self) -> None:
        self.jobs.clear()


_default_queue = InMemoryQueue()


def get_queue() -> InMemoryQueue:
    return _default_queue


async def enqueue_review_job(**payload: Any) -> JobRecord:
    return await get_queue().enqueue("run_review", **payload)
