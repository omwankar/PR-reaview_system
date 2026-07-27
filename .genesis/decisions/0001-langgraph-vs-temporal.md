# ADR-001: LangGraph vs Temporal

**Status:** Accepted  
**Date:** 2026-07-26

## Context
Need parallel fan-out of four specialist agents, checkpointed workflow state, and clean retries on LLM/tool failure.

## Decision
Use LangGraph for Phases 1–12, behind `backend/core/workflow_engine.py` (`run` / `resume` / `get_state`). Checkpoint to Redis (same as ARQ queue).

## Consequences
- Zero extra orchestration infra early
- Revisit Temporal if sustained concurrent workflows > 50/min, cross-service coordination needed, or Redis checkpoint durability insufficient
- Swap = new engine impl only; orchestrator code imports the abstract interface
