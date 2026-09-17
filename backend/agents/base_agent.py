"""Shared specialist base — BudgetGuard + events + grounding invariant."""

from __future__ import annotations

from models.findings import AgentType, Finding, Severity
from economics.budget_guard import BudgetExceeded, BudgetGuard
from observability.events import EventEmitter


class BaseSpecialist:
    agent_type: AgentType
    prompt_version: str = "v1"

    def __init__(
        self,
        *,
        budget: BudgetGuard | None = None,
        events: EventEmitter | None = None,
        llm_callable=None,  # type: ignore[no-untyped-def]
    ) -> None:
        self.budget = budget or BudgetGuard()
        self.events = events or EventEmitter()
        self._llm = llm_callable

    async def review(self, *, review_id: str, diff: str, context: list[str]) -> list[Finding]:
        await self.events.emit(
            review_id=review_id,
            event_type="span.start",
            agent_type=self.agent_type,
            payload={"prompt_version": self.prompt_version},
        )
        if not context:
            await self.events.emit(
                review_id=review_id,
                event_type="escalation",
                agent_type=self.agent_type,
                payload={"reason": "empty_retrieval_context"},
            )
            await self.events.emit(
                review_id=review_id,
                event_type="span.end",
                agent_type=self.agent_type,
                payload={"findings": 0, "escalate": True},
            )
            return []

        try:
            await self.budget.check_and_reserve(estimated_usd=0.02)
        except BudgetExceeded:
            await self.events.emit(
                review_id=review_id,
                event_type="decision",
                agent_type=self.agent_type,
                payload={"blocked": "budget"},
            )
            raise

        findings = await self._produce(review_id=review_id, diff=diff, context=context)
        await self.events.emit(
            review_id=review_id,
            event_type="span.end",
            agent_type=self.agent_type,
            payload={"findings": len(findings)},
        )
        return findings

    async def _produce(self, *, review_id: str, diff: str, context: list[str]) -> list[Finding]:
        if self._llm is not None:
            raw = await self._llm(
                agent_type=self.agent_type,
                diff=diff,
                context=context,
                prompt_version=self.prompt_version,
                review_id=review_id,
            )
            return [Finding.model_validate(item) for item in raw]
        return self._stub_findings(diff=diff)

    def _stub_findings(self, *, diff: str) -> list[Finding]:
        """Deterministic stub used when no LLM is wired (M3 / dry-run)."""
        if not diff.strip():
            return []
        return [
            Finding(
                agent_type=self.agent_type,
                severity=Severity.MEDIUM,
                category=f"{self.agent_type}.stub",
                summary=f"Stub {self.agent_type} finding",
                file_path=f"{self.agent_type}_example.py",
                line_start=1,
                line_end=1,
                suggestion="Review this change carefully.",
                confidence=0.82,
                rationale=f"Stub rationale for {self.agent_type} grounded on retrieved context.",
            )
        ]
