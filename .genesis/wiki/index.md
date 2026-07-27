# Wiki Index — ai-pr-review-agent

The project knowledge base. Same schema as the agentic-swe-kit wiki: concept pages in `concepts/`,
each with frontmatter and ≥2 `[[wikilinks]]`. The L3 RESEARCH loop writes here; G0 reads here first.

> **Read this file before any milestone (G0 step 1).** Pick candidate pages by name-matching the
> milestone's nouns, then drill in. The wiki is what prevents rebuilding work that already exists.

## Entities (the things this system has)
- [[concepts/Finding]] — structured review unit: agent_type, severity, file/line, confidence, rationale
- [[concepts/SpecialistAgent]] — security | quality | tests | docs parallel reasoners
- [[concepts/Aggregator]] — merge, dedup, score, HITL route
- [[concepts/SupabaseSpine]] — one Supabase Postgres store: memory + truth + time
- [[concepts/BudgetGuard]] — hard-block LLM when daily spend exceeds cap

## Concepts (how it works)
- [[concepts/SelectiveReview]] — reclaim senior attention; high-value findings only
- [[concepts/AgenticFanOut]] — LangGraph Send API; four specialists then join
- [[concepts/HybridRetrieval]] — pgvector HNSW + FTS GIN, fused by RRF
- [[concepts/EventsSpine]] — agent_events table feeds trace + audit + cost
- [[concepts/ConfidenceHITL]] — auto-post vs approval queue vs CRITICAL escalate

## Sources (research distilled by L3)
- Architecture study (2026-07-22) — first-principles derivation; ADRs 001–004 — see `.genesis/decisions/`

## Seeded from agentic-swe-kit
Relevant global concept pages for this project's phases (pointers only — read on demand).
Set `AGENTIC_SWE_WIKI_ROOT` to `C:/Users/vaibh/OneDrive/Desktop/agentic-swe-kit/wiki` (or your install path).

- `$AGENTIC_SWE_WIKI_ROOT/clean-architecture/` — modular monolith / inward dependencies (ADR-002)
- `$AGENTIC_SWE_WIKI_ROOT/llmops-ai-agents/` — orchestration, RAG, eval, prompts (phases 4–9, 18–20)
- `$AGENTIC_SWE_WIKI_ROOT/distributed-systems/` — queues, timeouts, fan-out/join (phases 4, 12–13)
- `$AGENTIC_SWE_WIKI_ROOT/designing-data-intensive-applications/` — storage shapes, indexes (phases 6, 14)
- `$AGENTIC_SWE_WIKI_ROOT/security-engineering/` — threat model, injection, trust boundaries (phase 11)
- `$AGENTIC_SWE_WIKI_ROOT/pragmatic-programmer/` — trade-offs, reversible decisions (ADR-001 seam)
