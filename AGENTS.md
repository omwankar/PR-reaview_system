# AGENTS.md — ai-pr-review-agent

## Governance
- `.genesis/DONE.html` and `.genesis/PLAN.md` are LOCKED — do not edit without explicit user request.
- Read `.genesis/KICKOFF.md` on every cold start.
- L4 VERIFY must be a separate model/session from the maker.
- Never mark a milestone done without L4 APPROVE and a green demo command.

## Architecture invariants (see context-graph.json)
- Ingress: HMAC → idempotency → enqueue → 200 (no inline LLM).
- Four specialists only; Findings must be schema-valid.
- No specialist call without retrieval (or explicit empty-context escalate).
- Every action → `agent_events`.
- Auto-post only if confident and non-CRITICAL.
- BudgetGuard before every LLM call.

## Stack intent
FastAPI · Redis/ARQ · LangGraph · Supabase · Next.js · Railway
