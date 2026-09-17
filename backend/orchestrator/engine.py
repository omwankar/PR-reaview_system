"""LangGraph fan-out orchestrator behind WorkflowEngine (ADR-001)."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from agents.aggregator import aggregate
from agents.specialists import DocsAgent, QualityAgent, SecurityAgent, TestsAgent
from core.workflow_engine import WorkflowEngine, WorkflowState
from models.findings import Finding


class GraphState(TypedDict, total=False):
    review_id: str
    repo: str
    pr_number: int
    diff: str
    context: list[str]
    agent_type: str
    findings: Annotated[list[dict[str, Any]], operator.add]
    review: dict[str, Any]
    crash_after: str | None
    phases: Annotated[list[str], operator.add]


_AGENTS = {
    "security": SecurityAgent,
    "quality": QualityAgent,
    "tests": TestsAgent,
    "docs": DocsAgent,
}


async def _fanout(state: GraphState) -> list[Send]:
    return [
        Send(
            "specialist",
            {
                "review_id": state["review_id"],
                "diff": state.get("diff", ""),
                "context": state.get("context", ["stub context"]),
                "agent_type": name,
                "crash_after": state.get("crash_after"),
                "findings": [],
            },
        )
        for name in _AGENTS
    ]


async def _aggregate(state: GraphState) -> dict[str, Any]:
    by_agent: dict[str, list[Finding]] = {k: [] for k in _AGENTS}
    for raw in state.get("findings", []):
        f = Finding.model_validate(raw)
        by_agent[f.agent_type].append(f)
    review = aggregate(
        review_id=state["review_id"],
        repo=state.get("repo", "acme/demo"),
        pr_number=int(state.get("pr_number") or 1),
        buckets=list(by_agent.values()),
    )
    return {"review": review.model_dump(mode="json"), "phases": ["aggregated"]}


def build_graph(
    checkpointer: MemorySaver | None = None,
    *,
    llm_callable=None,  # type: ignore[no-untyped-def]
    budget=None,  # type: ignore[no-untyped-def]
    events=None,  # type: ignore[no-untyped-def]
):
    async def specialist_node(state: GraphState) -> dict[str, Any]:
        agent_type = state["agent_type"]
        if state.get("crash_after") == f"specialist:{agent_type}":
            raise RuntimeError(f"injected crash after specialist:{agent_type}")
        agent = _AGENTS[agent_type](
            llm_callable=llm_callable,
            budget=budget,
            events=events,
        )
        findings = await agent.review(
            review_id=state["review_id"],
            diff=state.get("diff", "diff --git a/example.py b/example.py\n+print(1)"),
            context=state.get("context") or ["stub context"],
        )
        return {
            "findings": [f.model_dump(mode="json") for f in findings],
            "phases": [f"specialist:{agent_type}"],
        }

    g = StateGraph(GraphState)
    g.add_node("specialist", specialist_node)
    g.add_node("aggregate", _aggregate)
    g.add_conditional_edges(START, _fanout, ["specialist"])
    g.add_edge("specialist", "aggregate")
    g.add_edge("aggregate", END)
    return g.compile(checkpointer=checkpointer or MemorySaver())


class LangGraphWorkflowEngine(WorkflowEngine):
    def __init__(
        self,
        checkpointer: MemorySaver | None = None,
        *,
        llm_callable=None,  # type: ignore[no-untyped-def]
        budget=None,  # type: ignore[no-untyped-def]
        events=None,  # type: ignore[no-untyped-def]
    ) -> None:
        self._checkpointer = checkpointer or MemorySaver()
        self._graph = build_graph(
            self._checkpointer,
            llm_callable=llm_callable,
            budget=budget,
            events=events,
        )
        self._meta: dict[str, dict[str, Any]] = {}

    async def run(self, review_id: str, payload: dict[str, Any]) -> WorkflowState:
        self._meta[review_id] = {"payload": payload}
        config = {"configurable": {"thread_id": review_id}}
        initial: GraphState = {
            "review_id": review_id,
            "repo": payload.get("repo", "acme/demo"),
            "pr_number": int(payload.get("pr_number") or 1),
            "diff": payload.get("diff", "diff --git a/example.py b/example.py\n+print(1)"),
            "context": payload.get("context") or ["stub context"],
            "crash_after": payload.get("crash_after"),
            "findings": [],
            "phases": [],
        }
        try:
            result = await self._graph.ainvoke(initial, config=config)
        except RuntimeError as exc:
            return WorkflowState(
                review_id=review_id,
                status="crashed",
                payload=payload,
                error=str(exc),
            )
        review = result.get("review") or {}
        return WorkflowState(
            review_id=review_id,
            status="completed",
            payload=payload,
            findings=review.get("findings", result.get("findings", [])),
            route=review.get("decision"),
        )

    async def resume(self, review_id: str) -> WorkflowState:
        meta = self._meta.get(review_id, {})
        payload = dict(meta.get("payload") or {})
        # Clear crash injection so resume can complete.
        payload.pop("crash_after", None)
        return await self.run(review_id, payload)

    async def get_state(self, review_id: str) -> WorkflowState | None:
        config = {"configurable": {"thread_id": review_id}}
        snap = await self._graph.aget_state(config)
        if not snap.values:
            return None
        values = snap.values
        review = values.get("review") or {}
        return WorkflowState(
            review_id=review_id,
            status="completed" if review else "running",
            payload={},
            findings=review.get("findings", values.get("findings", [])),
            route=review.get("decision"),
        )
