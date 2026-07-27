"""LangGraph fan-out + checkpoint resume (M3)."""

from __future__ import annotations

import pytest
from langgraph.checkpoint.memory import MemorySaver

from orchestrator.engine import LangGraphWorkflowEngine


@pytest.mark.asyncio
async def test_fanout_produces_four_agent_findings():
    engine = LangGraphWorkflowEngine(checkpointer=MemorySaver())
    state = await engine.run(
        "rev-1",
        {"repo": "acme/demo", "pr_number": 1, "diff": "+x = 1\n", "context": ["ctx"]},
    )
    assert state.status == "completed"
    agent_types = {f["agent_type"] for f in state.findings}
    assert agent_types == {"security", "quality", "tests", "docs"}
    assert state.route in {"auto_post", "approval_queue", "escalate"}


@pytest.mark.asyncio
async def test_crash_mid_run_then_resume():
    saver = MemorySaver()
    engine = LangGraphWorkflowEngine(checkpointer=saver)
    crashed = await engine.run(
        "rev-crash",
        {
            "repo": "acme/demo",
            "pr_number": 2,
            "diff": "+y = 2\n",
            "context": ["ctx"],
            "crash_after": "specialist:security",
        },
    )
    assert crashed.status == "crashed"

    resumed = await engine.resume("rev-crash")
    assert resumed.status == "completed"
    assert len(resumed.findings) >= 1
