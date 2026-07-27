-- Supabase / Postgres schema for ai-pr-review-agent (ADR-003)
-- Apply via: psql "$SUPABASE_DATABASE_URL" -f scripts/migrations/001_supabase_spine.sql

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS agent_events (
  id TEXT PRIMARY KEY,
  review_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  agent_type TEXT,
  payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0,
  ts TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_agent_events_review_ts ON agent_events (review_id, ts);
CREATE INDEX IF NOT EXISTS idx_agent_events_ts ON agent_events (ts);

CREATE TABLE IF NOT EXISTS code_chunks (
  id TEXT PRIMARY KEY,
  repo TEXT NOT NULL,
  path TEXT NOT NULL,
  start_line INT NOT NULL,
  end_line INT NOT NULL,
  content TEXT NOT NULL,
  content_tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
  embedding vector(256)
);
CREATE INDEX IF NOT EXISTS idx_code_chunks_repo ON code_chunks (repo);
CREATE INDEX IF NOT EXISTS idx_code_chunks_fts ON code_chunks USING GIN (content_tsv);
CREATE INDEX IF NOT EXISTS idx_code_chunks_hnsw ON code_chunks
  USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS pr_review_records (
  id TEXT PRIMARY KEY,
  review_id TEXT UNIQUE NOT NULL,
  repo TEXT NOT NULL,
  pr_number INT NOT NULL,
  decision TEXT NOT NULL,
  overall_confidence DOUBLE PRECISION NOT NULL DEFAULT 0,
  findings JSONB NOT NULL DEFAULT '[]'::jsonb,
  status TEXT NOT NULL DEFAULT 'open'
);

CREATE TABLE IF NOT EXISTS hitl_feedback (
  id TEXT PRIMARY KEY,
  review_id TEXT NOT NULL,
  action TEXT NOT NULL,
  evidence TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_hitl_feedback_review ON hitl_feedback (review_id);

CREATE MATERIALIZED VIEW IF NOT EXISTS agent_health_1m AS
SELECT
  date_trunc('minute', ts) AS bucket,
  coalesce(agent_type, 'system') AS agent_type,
  count(*) AS events,
  sum(cost_usd) AS cost_usd
FROM agent_events
GROUP BY 1, 2;

CREATE MATERIALIZED VIEW IF NOT EXISTS pr_cost_hourly AS
SELECT
  date_trunc('hour', ts) AS bucket,
  review_id,
  sum(cost_usd) AS cost_usd,
  count(*) AS events
FROM agent_events
GROUP BY 1, 2;
