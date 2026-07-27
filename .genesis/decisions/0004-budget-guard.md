# ADR-004: Cost control via BudgetGuard + cost materialized views

**Status:** Accepted  
**Date:** 2026-07-26

## Context
LLM spend can run away unobserved. Cost ledger must share the events spine.

## Decision
Every LLM/tool span emits to `agent_events`. Materialized view `agent_health_1m` (refreshed on a schedule from Supabase Postgres) powers dashboards and BudgetGuard. BudgetGuard reads day spend at the top of every agent run and hard-blocks before the next LLM call if the daily cap is exceeded.

## Consequences
- Cost attribution per agent/model is first-class
- No LLM call without a prior budget check in base_agent
