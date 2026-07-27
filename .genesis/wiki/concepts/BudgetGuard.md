---
title: BudgetGuard
updated: 2026-07-26
---

# BudgetGuard

Reads day spend from `agent_health_1m` materialized view; hard-blocks before LLM call if
over daily cap. ADR-004.

See also: [[EventsSpine]], [[SupabaseSpine]], [[SpecialistAgent]]
