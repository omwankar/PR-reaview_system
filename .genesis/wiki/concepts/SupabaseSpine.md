---
title: SupabaseSpine
updated: 2026-07-26
---

# SupabaseSpine

One Supabase Postgres database carries three lanes: `code_chunks` (memory via pgvector HNSW + FTS),
review/HITL tables (truth), `agent_events` + cost materialized views (time). Redis is queue/cache
only. ADR-003.

See also: [[HybridRetrieval]], [[EventsSpine]], [[BudgetGuard]]
