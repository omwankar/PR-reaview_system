"""Abstract workflow engine — LangGraph lives behind this seam (ADR-001)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class WorkflowState(BaseModel):
    review_id: str
    status: str = "pending"
    payload: dict[str, Any] = Field(default_factory=dict)
    findings: list[dict[str, Any]] = Field(default_factory=list)
    route: str | None = None
    error: str | None = None


class WorkflowEngine(ABC):
    """Swap LangGraph for Temporal later without touching orchestrator callers."""

    @abstractmethod
    async def run(self, review_id: str, payload: dict[str, Any]) -> WorkflowState:
        """Start a new review workflow."""

    @abstractmethod
    async def resume(self, review_id: str) -> WorkflowState:
        """Resume from the latest checkpoint after crash/kill."""

    @abstractmethod
    async def get_state(self, review_id: str) -> WorkflowState | None:
        """Read current workflow state without advancing."""
