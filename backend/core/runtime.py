"""Process-wide services shared by the API, worker, and dashboard."""

from __future__ import annotations

from dataclasses import dataclass, field

from economics.budget_guard import BudgetGuard
from memory.retriever import HybridRetriever
from observability.events import EventEmitter


@dataclass
class AppRuntime:
    budget: BudgetGuard = field(default_factory=BudgetGuard)
    events: EventEmitter = field(default_factory=EventEmitter)
    retriever: HybridRetriever = field(default_factory=HybridRetriever)
    reviews: dict[str, dict] = field(default_factory=dict)
    db: dict = field(default_factory=lambda: {"configured": False, "ok": False})


_runtime: AppRuntime | None = None


def get_runtime() -> AppRuntime:
    global _runtime
    if _runtime is None:
        _runtime = AppRuntime()
    return _runtime


def reset_runtime() -> AppRuntime:
    global _runtime
    _runtime = AppRuntime()
    return _runtime
