# decisions-manifest — ai-pr-review-agent
Generated: 2026-07-26 via architecture study + kickoff (user: "ok do it")
Amended: 2026-07-26 — durable spine switched from Tiger Cloud to Supabase (user request)

## Trade-off ranking
1. reliability — degrade to slower-but-correct, never fast-but-wrong
2. maintainability — modular monolith, one data spine, swap-behind-interface
3. cost — BudgetGuard, cost matviews, model routing
4. speed — webhook ack fast; review latency secondary to correctness

## Scale
Launch: internal / single-org; tens of PRs/day; one Redis worker pool
12 months: multi-repo; sustained concurrent workflows may approach 50/min — revisit Temporal (ADR-001)

## Project type
production-intended capstone (shippable internal tool first; public product later)

## Performance constraints (non-negotiable)
- Webhook ingress returns 200 within GitHub's ack window (enqueue only; no inline LLM)
- Every node / outbound call has a timeout
- Dashboard economics reads cost materialized views, not raw event scans

## UX / brand constraints
Next.js ops dashboard: review list, HITL queue, trace viewer, cost/economics.
Agent transparency over marketing chrome. Preserve design-system skill for frontend milestones.

## Failure behaviour
Slower-but-correct. Retries + circuit breakers. Partial specialist failure → aggregator proceeds with available findings + escalate if incomplete. CRITICAL or low confidence → human queue, never silent auto-post.

## Integration points
- GitHub App (webhooks, post reviews)
- Supabase Postgres (pgvector HNSW, FTS, agent_events + cost matviews)
- Redis + ARQ (queue + LangGraph checkpoints)
- OpenAI (embeddings text-embedding-3-large 256-dim + LLM)
- Railway (deploy target)

## Auth requirements
GitHub HMAC webhook verification; GitHub App private key for API; dashboard RBAC for HITL approve/dispute; secrets only in `.env`.

## Compliance constraints
Immutable `agent_events` audit trail; no secrets in prompts/logs (masking); explainability per finding (rationale + retrieved context refs).

## Primary failure mode (the honest one)
Confident hallucination on ungrounded diffs → wrong review posted → developer complacency ("almost-right" problem).

## Quality bar ("embarrassed to ship if...")
Findings without file/line + rationale + confidence; duplicate reviews on webhook retry; posting CRITICAL without human path; runaway token spend without BudgetGuard.

## Known unknowns → research spikes needed
- Supabase pgvector HNSW sizing + matview refresh cadence on free/pro tier
- Confidence threshold calibration (needs golden set before tuning)
- When Redis checkpointing is insufficient vs Temporal

## Assumptions never stated aloud (agent-inferred)
- Architecture study (Ayush Singh / ai-pr-review-agent) is the locked design intent
- LangGraph for Phases 1–12; Temporal only if scale forces it
- One durable DB (Supabase); Redis stays for queue/cache only
- Four specialists: security, quality, tests, docs
- HITL level: "human handles exceptions" with CRITICAL escalation
