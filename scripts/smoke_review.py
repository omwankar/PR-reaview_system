import asyncio

from core.config import get_settings
from pipeline.service import run_review_pipeline


async def main() -> None:
    settings = get_settings()
    live = settings.live_llm_enabled()
    result = await run_review_pipeline(
        {
            "review_id": "live-smoke-1",
            "repo": "acme/demo",
            "pr_number": 42,
            "diff": (
                "diff --git a/auth.py b/auth.py\n"
                "+++ b/auth.py\n"
                "+password = request.GET['p']\n"
            ),
        }
    )
    print("llm_mode:", "live" if live else "stub")
    print("status:", result.get("status"))
    print("decision:", result.get("decision"))
    print("findings:", len(result.get("findings") or []))
    print("posted:", (result.get("post") or {}).get("posted"), "dry_run:", (result.get("post") or {}).get("dry_run"))


if __name__ == "__main__":
    asyncio.run(main())
