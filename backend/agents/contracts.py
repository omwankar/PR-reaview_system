from typing import Protocol

from models.findings import AgentType, Finding


class SpecialistAgent(Protocol):
    agent_type: AgentType

    async def review(self, *, review_id: str, diff: str, context: list[str]) -> list[Finding]:
        """Produce schema-valid Findings for one concern area."""
