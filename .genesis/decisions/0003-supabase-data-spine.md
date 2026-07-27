# ADR-003: Supabase as single durable data spine

**Status:** Accepted  
**Date:** 2026-07-26  
**Supersedes:** Tiger Cloud / TimescaleDB as the durable store (withdrawn before any app code)

## Context
Three data shapes: semantic memory (vectors), review truth (relational), time-ordered events (time-series). Reflex is three databases. User preference: Supabase over Tiger Cloud.

## Decision
One Supabase (Postgres) project carries all durable state:
- Memory: `code_chunks` + **pgvector** (HNSW cosine) + FTS (`content_tsv` GIN)
- Truth: `pr_review_records`, `finding_records`, `hitl_*`
- Time: append-only `agent_events` (btree/BRIN on `ts`) + **materialized views** `agent_health_1m`, `pr_cost_hourly` (refreshed on a schedule; not Timescale continuous aggregates)

Redis remains for queue/cache only — not the durable spine.

Connection via `SUPABASE_DATABASE_URL` (direct Postgres) and optional `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` for platform APIs.

## Consequences
- One backup, one join path for "PR → retrieved chunks → review → cost"
- SQLAlchemy for relational; asyncpg for hot event/chunk paths
- Rejected: Tiger Cloud, Qdrant+Postgres split, plain Postgres alone, ClickHouse for events, Jaeger as product audit
- No DiskANN / hypertables — use pgvector HNSW + indexed events + matviews instead
