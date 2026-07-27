---
title: EventsSpine
updated: 2026-07-26
---

# EventsSpine

Append-only `agent_events` table (indexed on `ts`, `review_id`): span.start/end, llm.call,
tool.call, decision, escalation. Powers trace viewer, audit trail, and cost ledger (via
materialized views `agent_health_1m`, `pr_cost_hourly`).

See also: [[SupabaseSpine]], [[BudgetGuard]], [[AgenticFanOut]]
