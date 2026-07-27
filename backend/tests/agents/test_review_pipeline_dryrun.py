"""Live pipeline dry-run: BudgetGuard + structured findings + GitHub dry-run (M6)."""

from __future__ import annotations

import pytest

from agents.aggregator import aggregate
from agents.specialists import DocsAgent, QualityAgent, SecurityAgent, TestsAgent
from economics.budget_guard import BudgetExceeded, BudgetGuard
from integrations.github import GitHubPoster
from models.findings import ReviewDecision, Severity
from prompts.registry import get_prompt


@pytest.mark.asyncio
async def test_review_pipeline_dryrun_and_budget():
    assert "security" in get_prompt("security.v1").lower()

    budget = BudgetGuard(daily_cap_usd=1.0)
    agents = [
        SecurityAgent(budget=budget),
        QualityAgent(budget=budget),
        TestsAgent(budget=budget),
        DocsAgent(budget=budget),
    ]
    buckets = []
    for agent in agents:
        findings = await agent.review(
            review_id="dry-1",
            diff="+password = request.GET['p']\n",
            context=["auth helpers"],
        )
        assert all(f.agent_type == agent.agent_type for f in findings)
        buckets.append(findings)

    review = aggregate(review_id="dry-1", repo="acme/demo", pr_number=9, buckets=buckets)
    assert review.findings
    assert review.decision in {
        ReviewDecision.AUTO_POST,
        ReviewDecision.APPROVAL_QUEUE,
        ReviewDecision.ESCALATE,
    }

    # Force auto-post path for dry-run poster
    review.decision = ReviewDecision.AUTO_POST
    poster = GitHubPoster(dry_run=True)
    result = await poster.post_review(review)
    assert result["posted"] is True
    assert result["dry_run"] is True
    assert len(poster.posts) == 1

    # Duplicate post blocked
    result2 = await poster.post_review(review)
    assert result2["posted"] is False

    # Budget hard-block
    tight = BudgetGuard(daily_cap_usd=0.01)
    tight.seed_spend(0.01)
    with pytest.raises(BudgetExceeded):
        await SecurityAgent(budget=tight).review(
            review_id="dry-2",
            diff="+x\n",
            context=["c"],
        )


@pytest.mark.asyncio
async def test_critical_never_auto_posts_via_decision():
    from models.findings import Finding

    findings = [
        Finding(
            agent_type="security",
            severity=Severity.CRITICAL,
            category="inj",
            summary="crit",
            file_path="a.py",
            line_start=1,
            line_end=1,
            suggestion="fix",
            confidence=0.99,
            rationale="bad",
        )
    ]
    review = aggregate(review_id="c1", repo="acme/demo", pr_number=1, buckets=[findings])
    assert review.decision == ReviewDecision.ESCALATE
    poster = GitHubPoster(dry_run=True)
    out = await poster.post_review(review)
    assert out["posted"] is False
