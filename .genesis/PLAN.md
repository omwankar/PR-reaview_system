# PLAN — ai-pr-review-agent

The machine-parseable implementation plan. Mirrors the milestone table in `DONE.html` (DONE.html is the
human/visual view; this is the one loops read). Sliced so each milestone ships in one L1 BUILD pass.

> Slicing rule: a milestone must have (a) a single clear outcome, (b) an exact **demo command** that
> proves it, and (c) a freeze boundary of files it may touch. If you can't write the demo command,
> the milestone is too vague — split it.

---

## Brainstorm (G0.5 — fill before slicing milestones)

> Three fundamentally different approaches to the cognitive job. Pick one. Record the rationale.

### Approach A — Single-prompt reviewer
One LLM call over the full diff; post comments. Minimal infra.
- Strengths: ships a demo in hours; low ops surface
- Weaknesses: shallow across concerns; ungrounded hallucination; no audit/cost/HITL spine

### Approach B — Agentic fan-out + multi-store
Four specialist agents + Qdrant + Postgres + separate events TSDB + Redis.
- Strengths: specialist depth; industry-shaped components
- Weaknesses: three durable stores to join/backup/fail; harder product questions ("what did we retrieve and spend for this PR?")

### Approach C — Agentic fan-out + one Supabase spine (chosen)
Four specialists via LangGraph, hybrid RAG, confidence HITL, Redis queue — all durable state on Supabase Postgres (pgvector + truth + events/matviews).
- Strengths: grounded, auditable, cost-aware, selective; one durable spine; easy local/cloud Postgres
- Weaknesses: no Timescale hypertables (use indexes + matviews); LangGraph scale ceiling (mitigated by workflow_engine seam)

### Chosen: C — Reclaims senior attention with selective, grounded, provable review; one spine keeps memory/truth/time joinable (ADR-001–004).

---

## Milestones

### M1 — Modular skeleton + ADRs + Finding contract
- **Outcome:** Repo layout exists; core workflow_engine interface; Finding/Review pydantic contracts; ADRs committed; `make typecheck` (or `ruff`/`mypy`) green on stubs.
- **Phase (swe-master):** 0–1 System Architecture
- **Files / freeze boundary:** `backend/core/**`, `backend/models/**`, `backend/agents/contracts.py`, `pyproject.toml`, `README.md`, `.genesis/decisions/**`, `scripts/**`
- **Demo command:** `cd backend && python -c "from models.findings import Finding; from core.workflow_engine import WorkflowEngine; print('ok')"`
- **Success criteria:** Import path works; Finding fields match L2 contract; workflow_engine ABC has run/resume/get_state; no LangGraph import outside orchestrator package.
- **Loops:** L1, L4
- **Skills:** canon + modular-architecture + tdd
- **Token budget:** 50000

### M2 — FastAPI ingress: HMAC + idempotency + enqueue
- **Outcome:** GitHub webhook endpoint verifies signature, dedups by delivery id, enqueues ARQ job, returns 200 without running review.
- **Phase:** 3 Backend & API
- **Files:** `backend/webhook_receiver/**`, `backend/job_queue/**`, `backend/api/**`, `backend/reliability/idempotency.py`, `tests/webhook/**`
- **Demo command:** `cd backend && pytest tests/webhook -q` (includes forged-sig reject + duplicate delivery ack-once)
- **Success criteria:** Invalid HMAC → 401; duplicate X-GitHub-Delivery → 200 no second job; valid → job in Redis.
- **Loops:** L1, L4
- **Skills:** canon + production-readiness + tdd
- **Token budget:** 50000

### M3 — LangGraph fan-out + stub specialists + aggregator
- **Outcome:** Orchestrator fans to 4 parallel stub agents; aggregator merges Findings; checkpoints resume after kill.
- **Phase:** 4 + 8 Workflow / Multi-agent
- **Files:** `backend/orchestrator/**`, `backend/agents/**`, `backend/core/workflow_engine.py`, `tests/orchestrator/**`
- **Demo command:** `cd backend && pytest tests/orchestrator/test_fanout_checkpoint.py -q`
- **Success criteria:** Four nodes run in parallel (stub); join before aggregator; crash mid-run resumes from checkpoint; structured Findings only.
- **Loops:** L1, L4
- **Skills:** canon + llmops-ai-agents + distributed-systems + tdd
- **Token budget:** 50000

### M4 — Supabase schema + agent_events spine
- **Outcome:** Migration creates code_chunks, agent_events, cost matviews; emit_agent_event writes rows.
- **Phase:** 10 + 13–14 Observability / Infra / Data
- **Files:** `scripts/migrations/**`, `backend/database/**`, `backend/observability/**`, `tests/observability/**`
- **Demo command:** `cd backend && pytest tests/observability/test_events_spine.py -q`
- **Success criteria:** Extensions present (or skipped with clear marker if no Supabase); event insert + SELECT by review_id ORDER BY ts works.
- **Loops:** L1, L3, L4
- **Skills:** canon + data-systems-engineering + production-readiness
- **Token budget:** 50000

### M5 — Hybrid retrieval (pgvector HNSW + FTS)
- **Outcome:** Ingest sample repo chunks; hybrid retrieve top-k for a diff query.
- **Phase:** 6 Memory Architecture
- **Files:** `backend/memory/**`, `backend/data/**`, `tests/memory/**`
- **Demo command:** `cd backend && pytest tests/memory/test_hybrid_retrieval.py -q`
- **Success criteria:** Vector + FTS paths both contribute; RRF merge returns top-k; empty index returns safe empty + escalate flag.
- **Loops:** L1, L4
- **Skills:** canon + llmops-ai-agents + data-systems-engineering + tdd
- **Token budget:** 50000

### M6 — Live specialists + BudgetGuard + GitHub post path
- **Outcome:** Real LLM specialists (versioned prompts) produce Findings; BudgetGuard blocks over cap; high-confidence non-CRITICAL posts to GitHub (or recorded dry-run).
- **Phase:** 5 + 8 + 16 LLM / Multi-agent / Economics
- **Files:** `backend/agents/**`, `backend/prompts/**`, `backend/economics/**`, `backend/integrations/**`, `tests/agents/**`
- **Demo command:** `cd backend && pytest tests/agents/test_review_pipeline_dryrun.py -q`
- **Success criteria:** Structured output validated; budget hard-block tested; dry-run posts recorded without network when `GITHUB_DRY_RUN=1`.
- **Loops:** L1, L4
- **Skills:** canon + llmops-ai-agents + security-engineering + tdd
- **Token budget:** 50000

### M7 — HITL gate + dispute + feedback
- **Outcome:** Low confidence or CRITICAL → hitl queue; approve/reject/dispute APIs; feedback stored.
- **Phase:** 19 Human-in-the-Loop
- **Files:** `backend/hitl/**`, `backend/api/hitl_router.py`, `tests/hitl/**`
- **Demo command:** `cd backend && pytest tests/hitl -q`
- **Success criteria:** Gate matrix from L7 covered by tests; dispute writes feedback row; no auto-post on CRITICAL.
- **Loops:** L1, L4
- **Skills:** canon + production-readiness + tdd
- **Token budget:** 50000

### M8 — Next.js dashboard (reviews, HITL, trace, cost)
- **Outcome:** Dashboard shell reads APIs: review list, HITL queue, trace by review_id, economics from aggregates.
- **Phase:** 2 + 17 Frontend / DX
- **Files:** `frontend/**`, `backend/api/**`
- **Demo command:** `cd frontend && npm run build && npm test -- --run`
- **Success criteria:** Four pages render against mocked API; no secrets in client bundle.
- **Loops:** L1, L4
- **Skills:** canon + design-system (MANDATORY) + tdd + qa
- **Token budget:** 50000

### M9 — Reliability + golden eval gate
- **Outcome:** Retries/circuit breakers verified under fault injection; golden dataset + regression gate script for CI.
- **Phase:** 9 + 12 + 18 Eval / Reliability / CI-for-AI
- **Files:** `backend/reliability/**`, `backend/evaluation/**`, `tests/reliability/**`, `.github/workflows/**`
- **Demo command:** `cd backend && pytest tests/reliability -q && python -m evaluation.regression_gate --fixture evaluation/golden`
- **Success criteria:** Fault injection does not double-post; regression gate exits non-zero on score drop.
- **Loops:** L1, L4
- **Skills:** canon + production-readiness + llmops-ai-agents + tdd
- **Token budget:** 50000

---

## Progress (loops append here on milestone completion — newest last)

- _(none yet — first loop fills this)_
