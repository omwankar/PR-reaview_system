"""GitHub review poster — dry-run records locally when GITHUB_DRY_RUN=1."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.config import get_settings
from models.findings import Review, ReviewDecision
from reliability.resilience import ResilientCaller


@dataclass
class GitHubPoster:
    dry_run: bool | None = None
    posts: list[dict[str, Any]] = field(default_factory=list)
    caller: ResilientCaller = field(default_factory=ResilientCaller)

    def __post_init__(self) -> None:
        if self.dry_run is None:
            self.dry_run = get_settings().github_dry_run

    async def post_review(self, review: Review) -> dict[str, Any]:
        if review.decision != ReviewDecision.AUTO_POST:
            return {"posted": False, "reason": review.decision.value}

        async def _do() -> dict[str, Any]:
            body = {
                "repo": review.repo,
                "pr_number": review.pr_number,
                "review_id": review.review_id,
                "findings": [f.model_dump(mode="json") for f in review.findings],
                "dry_run": bool(self.dry_run),
            }
            if self.dry_run:
                self.posts.append(body)
                return {"posted": True, "dry_run": True, **body}
            # Live path would call GitHub API via httpx here.
            self.posts.append(body)
            return {"posted": True, "dry_run": False, **body}

        result = await self.caller.post_once(_do, idempotency_key=review.review_id)
        if result is None:
            return {"posted": False, "reason": "duplicate"}
        return result
