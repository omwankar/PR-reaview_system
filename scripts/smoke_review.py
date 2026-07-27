import asyncio

from agents.aggregator import aggregate
from hitl.service import get_hitl
from integrations.github import GitHubPoster
from models.findings import Finding
from orchestrator.engine import LangGraphWorkflowEngine


async def main() -> None:
    engine = LangGraphWorkflowEngine()
    state = await engine.run(
        "live-smoke-1",
        {
            "repo": "acme/demo",
            "pr_number": 42,
            "diff": "+password = request.GET['p']\n",
            "context": ["auth helpers"],
        },
    )
    print("status:", state.status)
    print("route:", state.route)
    print("findings:", len(state.findings), sorted({f["agent_type"] for f in state.findings}))
    findings = [Finding.model_validate(f) for f in state.findings]
    review = aggregate(
        review_id="live-smoke-1",
        repo="acme/demo",
        pr_number=42,
        buckets=[findings],
    )
    print("decision:", review.decision.value, "confidence:", round(review.overall_confidence, 3))
    item = get_hitl().enqueue_from_review(review)
    print("hitl:", None if item is None else item.queue)
    poster = GitHubPoster(dry_run=True)
    out = await poster.post_review(review)
    print("post:", out.get("posted"), "dry_run:", out.get("dry_run", out.get("reason")))


if __name__ == "__main__":
    asyncio.run(main())
