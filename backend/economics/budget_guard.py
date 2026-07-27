from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from core.config import get_settings


class BudgetExceeded(Exception):
    """Hard-block before LLM when daily spend exceeds cap (ADR-004)."""


@dataclass
class BudgetGuard:
    daily_cap_usd: float | None = None
    _spent: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.daily_cap_usd is None:
            self.daily_cap_usd = get_settings().daily_budget_usd

    def _key(self) -> str:
        return date.today().isoformat()

    def day_spend(self) -> float:
        return self._spent.get(self._key(), 0.0)

    def record(self, usd: float) -> None:
        k = self._key()
        self._spent[k] = self.day_spend() + usd

    def seed_spend(self, usd: float) -> None:
        """Test helper / hydrate from matview."""
        self._spent[self._key()] = usd

    async def check_and_reserve(self, estimated_usd: float) -> None:
        cap = self.daily_cap_usd if self.daily_cap_usd is not None else 25.0
        if self.day_spend() + estimated_usd > cap:
            raise BudgetExceeded(
                f"daily budget ${cap:.2f} exceeded (spent ${self.day_spend():.4f})"
            )
        self.record(estimated_usd)
