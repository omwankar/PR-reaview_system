# AI PR Review Agent

Selective, multi-agent pull-request review system. Four specialists (security, quality, tests, docs) review a PR in parallel, merge findings through an aggregator, and only auto-post when confidence is high and nothing is CRITICAL — otherwise a human stays in the loop. Every action is recorded on a Supabase-backed events spine.

**Repo:** [omwankar/PR-reaview_system](https://github.com/omwankar/PR-reaview_system)

---

## Problem this solves

Senior engineers spend a lot of time on mechanical PR review: scanning for obvious security issues, missing tests, doc drift, and basic quality problems. That work is important but repetitive, and it competes with deep design review.

This project aims to **reclaim senior attention** by:

- Automating the mechanical, high-signal part of review
- Staying **selective** (not flooding PRs with noise)
- **Grounding** comments in retrieved code context
- Escalating uncertain or CRITICAL cases to humans
- Leaving an **audit trail** of what the agent did and spent

---

## Human review vs this system

| Aspect | Human reviewer | This system |
|--------|----------------|-------------|
| Speed | Minutes to hours per PR | Seconds to a few minutes after webhook |
| Coverage | Depends on time/energy; easy to miss cross-cutting issues | Four fixed lenses every time: security, quality, tests, docs |
| Depth | Strong on design, product, team context | Stronger on checklist-style / pattern-style findings; weaker on product intent |
| Consistency | Varies by person and day | Same pipeline and Finding contract every run |
| Accountability | Review comments + discussion | Append-only `agent_events` + optional HITL dispute |
| Cost | Expensive engineer time | LLM + infra cost (capped by BudgetGuard) |
| Risk | Fatigue / missed bugs | Hallucination / overconfident wrong comments |
| Decision | Human posts comments | Auto-post only if high confidence **and** no CRITICAL; else HITL queue |

### How they work together (intended model)

```text
PR opened
   │
   ├─► AI agent: mechanical, grounded findings (fast)
   │
   └─► Human: design, product judgment, CRITICAL / low-confidence cases
```

This is **not** meant to replace humans. It is **human-handles-exceptions** automation:

- High confidence + no CRITICAL → may auto-post
- Low confidence → approval queue
- Any CRITICAL → escalate (never silent auto-post)

---

## High-level architecture

```text
GitHub PR webhook
        │
        ▼
┌───────────────────┐
│ FastAPI ingress   │  HMAC verify → idempotency → enqueue → 200
│ (no LLM inline)   │
└─────────┬─────────┘
          │ job
          ▼
┌───────────────────┐
│ Queue (Redis/ARQ  │  today: in-memory queue for local/dev
│  designed)        │
└─────────┬─────────┘
          │
          ▼
┌───────────────────────────────────────────────┐
│ LangGraph orchestrator                        │
│                                               │
│   START → fan-out                             │
│      ├─ SecurityAgent                         │
│      ├─ QualityAgent                          │
│      ├─ TestsAgent                            │
│      └─ DocsAgent                             │
│           │                                   │
│           ▼                                   │
│        Aggregator (dedup + score + route)     │
└───────────────────────┬───────────────────────┘
                        │
          ┌─────────────┴─────────────┐
          ▼                           ▼
   auto_post                    HITL queue
   (GitHub dry-run/live)        (approve / reject / dispute)
          │                           │
          └─────────────┬─────────────┘
                        ▼
              Supabase Postgres spine
         (code_chunks · reviews · agent_events)
                        │
                        ▼
              Next.js ops dashboard
           (reviews · HITL · trace · cost)
```

### Stack

| Layer | Tech |
|-------|------|
| API / ingress | FastAPI |
| Orchestration | LangGraph (behind `WorkflowEngine` seam) |
| Agents | Four specialists + shared `BaseSpecialist` |
| Queue | Redis + ARQ (designed); in-memory stub locally |
| Data | Supabase Postgres (pgvector + FTS + events); SQLite locally |
| LLM | Groq (`openai/gpt-oss-20b` when `GROQ_API_KEY` is set) |
| Embeddings | Google Gemini (`gemini-embedding-2` when `GOOGLE_API_KEY` is set) |
| Frontend | Next.js |
| Deploy intent | Railway (or similar) |

### Architecture decisions (ADRs)

| ADR | Decision |
|-----|----------|
| 001 | LangGraph now; Temporal possible later behind `workflow_engine` |
| 002 | Modular monolith, inward-only dependencies |
| 003 | One Supabase DB = memory + truth + time; Redis = queue/cache only |
| 004 | BudgetGuard hard-blocks when daily LLM spend exceeds cap |

Details: `.genesis/decisions/`

---

## How the app works (end-to-end)

### 1. Webhook ingress

`POST /webhooks/github`

1. Verify `X-Hub-Signature-256` (HMAC)
2. Deduplicate with `X-GitHub-Delivery`
3. Enqueue a `run_review` job
4. Return **200 immediately**

Invariant: **never run LLM work inside the webhook**. That keeps GitHub happy and avoids duplicate expensive work on retries.

### 2. Worker + LangGraph fan-out

The worker starts `LangGraphWorkflowEngine.run(review_id, payload)`.

LangGraph:

1. Fans out to four parallel specialists (same node, different `agent_type`)
2. Each specialist receives `diff` + retrieved `context`
3. Joins results into the aggregator

### 3. Specialists (security / quality / tests / docs)

All four share `BaseSpecialist`:

1. Emit `span.start`
2. If no retrieval context → escalate / return empty (no ungrounded review)
3. BudgetGuard check before spend
4. Produce Findings:
   - **Today (default):** deterministic stub findings for learning/demo
   - **Live design:** LLM call with versioned prompt (`security.v1`, etc.) + diff + context
5. Emit `span.end`
6. Return schema-valid `Finding` objects

There is **no separate static analyzer** inside each agent today. Domain behavior is prompt + shared pipeline; detection quality depends on the LLM when wired.

A Finding includes: `agent_type`, `severity`, `category`, `summary`, `file_path`, `line_start`/`line_end`, `suggestion`, `confidence`, `rationale`.

### 4. Aggregator + HITL gate

1. Merge all findings
2. Dedup by `(file_path, line_start)` (keep highest confidence)
3. Compute overall confidence
4. Route:

| Condition | Decision |
|-----------|----------|
| Any `CRITICAL` finding | `escalate` |
| Overall confidence ≥ threshold (default 0.75) | `auto_post` |
| Otherwise | `approval_queue` |

### 5. Post or human review

- `auto_post` → GitHub poster (`GITHUB_DRY_RUN=1` records locally; `0` would call GitHub)
- Queue paths → HITL APIs / dashboard (approve, reject, dispute with evidence)

### 6. Observability & cost

Every span / decision / escalation should land in `agent_events`.  
BudgetGuard uses day spend to hard-block further LLM calls when over `DAILY_BUDGET_USD`.

Dashboard pages:

- **Reviews** — review list and decisions  
- **HITL** — pending human work  
- **Trace** — event timeline for a review  
- **Cost** — spend vs daily cap  

---

## Pros and cons

### Pros

- **Selective by design** — confidence + CRITICAL gate reduces noisy auto-comments
- **Multi-agent coverage** — four concerns every PR, in parallel
- **Auditable** — events spine for “what did the agent do / spend?”
- **Safer defaults** — no inline LLM on webhook; dry-run GitHub posting; budget hard-stop
- **Swappable orchestration** — LangGraph behind `WorkflowEngine` (Temporal later if needed)
- **Learning-friendly** — runs locally with stubs; clear module boundaries and ADRs
- **HITL built in** — humans stay owners of uncertain / CRITICAL cases

### Cons / limitations

- **Specialists are LLM/stub-driven** — no deep internal static analysis yet (Semgrep, Bandit, etc.)
- **Hallucination risk** — LLMs can invent issues; grounding + schema help but do not eliminate this
- **Weaker than seniors on product/design** — not a substitute for architectural review
- **Redis/ARQ and live LLM path are partially stubbed** — local queue is in-memory; OpenAI must be wired for real agent reasoning
- **Ops cost & complexity** — webhooks, keys, DB, queue, dashboard, budgets to operate well
- **Threshold tuning needed** — confidence cutoffs need a golden set before trusting auto-post in production
- **Not free at scale** — OpenAI + hosting costs grow with PR volume

### Trade-off summary

| Prefer this system when… | Prefer pure human review when… |
|--------------------------|--------------------------------|
| High PR volume, repetitive checks | Ambiguous product / design decisions |
| You want consistent baseline coverage | Security-critical changes needing expert deep-dive |
| You can afford HITL for exceptions | Tiny teams with few PRs and strong review culture |

---

## Repository layout

```text
backend/                 FastAPI app, agents, orchestrator, tests
  agents/                Specialists, aggregator, contracts
  orchestrator/          LangGraph engine (fan-out + aggregate)
  webhook_receiver/      HMAC + webhook route
  job_queue/             Queue + worker entry
  memory/                Hybrid retrieval (vector + FTS + RRF)
  database/              SQLAlchemy models / event sink
  hitl/                  Human-in-the-loop service
  economics/             BudgetGuard
  integrations/          GitHub poster (dry-run capable)
  evaluation/            Golden cases + regression gate
frontend/                Next.js ops dashboard
scripts/migrations/      Supabase SQL schema
.genesis/                Plan, ADRs, wiki, definition of done
.github/workflows/       CI
```

---

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env

# Sanity import
cd backend
python -c "from models.findings import Finding; from core.workflow_engine import WorkflowEngine; print('ok')"

# Tests
pytest -q
python -m evaluation.regression_gate --fixture evaluation/golden

# Smoke one review (stub specialists)
cd ..
set PYTHONPATH=backend   # PowerShell: $env:PYTHONPATH="backend"
python scripts/smoke_review.py

# API
cd backend
uvicorn api.app:app --reload --app-dir .

# Dashboard
cd ../frontend
npm install
npm run dev
```

## Demo

Safe live demo: real Groq + Gemini + Supabase, **no GitHub comments posted**.

1. Copy `.env.example` to `.env` and set `GROQ_API_KEY`, `GOOGLE_API_KEY`, and `SUPABASE_DATABASE_URL` (session pooler URL on IPv4).
2. Set `LLM_MODE=live`, `ENABLE_BACKGROUND_WORKER=1`, `GITHUB_DRY_RUN=1`.
3. Smoke one review:

```bash
# PowerShell: $env:PYTHONPATH="backend"
set PYTHONPATH=backend
python scripts/smoke_review.py
```

You should see `llm_mode: live` and a decision (`auto_post` / `approval_queue` / `escalate`). GitHub posting stays dry-run.

4. API + readiness:

```bash
cd backend
uvicorn api.app:app --reload --app-dir .
# GET http://localhost:8000/ready
```

`/ready` should report Groq, Google embeddings, and `supabase.ok: true`.

5. Optional manual review: `POST http://localhost:8000/api/reviews/run` with a `diff` body (and `X-Internal-Token` if you set one).
6. Ops UI: `cd frontend && npm install && npm run dev` → http://localhost:3000/reviews

Do not commit `.env`. Rotate any keys that were shared outside the repo.

### Environment

See `.env.example`. Important variables:

| Variable | Purpose |
|----------|---------|
| `SUPABASE_DATABASE_URL` | Postgres connection (asyncpg + SSL). Use the session pooler on IPv4 networks. |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_PUBLISHABLE_KEY` | Browser/publishable key (optional; server uses Postgres) |
| `GROQ_API_KEY` | Live specialist LLM (Groq) |
| `GOOGLE_API_KEY` | Live Gemini embeddings for hybrid RAG |
| `LLM_MODE` | `stub` / `auto` / `live` |
| `ENABLE_BACKGROUND_WORKER` | Drain the review queue in-process (`1` for local production-like runs) |
| `OPENAI_API_KEY` | Unused fallback; Groq is the live LLM |
| `GITHUB_WEBHOOK_SECRET` | Webhook HMAC |
| `GITHUB_TOKEN` | Optional; fetch private PR diffs |
| `GITHUB_APP_ID` / `GITHUB_PRIVATE_KEY_PATH` | Live GitHub posting |
| `GITHUB_DRY_RUN` | `1` = record posts locally (default) |
| `REDIS_URL` | Queue when using real ARQ |
| `DAILY_BUDGET_USD` | BudgetGuard cap |
| `CONFIDENCE_THRESHOLD` | Auto-post vs HITL |
| `CORS_ORIGINS` | Comma-separated dashboard origins |
| `INTERNAL_API_TOKEN` | Optional header for `POST /api/reviews/run` in production |

Never commit `.env` or `.pem` keys.

---

## Current status (honest)

| Area | Status |
|------|--------|
| Modular backend + Finding contract | Implemented |
| Webhook HMAC + idempotency + enqueue | Implemented |
| LangGraph fan-out + aggregator + HITL rules | Implemented |
| Dashboard shell | Implemented |
| Tests + golden regression gate | Implemented / green locally |
| Live Groq specialists + Google embeddings | Wired when keys are present (`LLM_MODE=live`) |
| Supabase Postgres spine | Connected via session pooler; reviews/events/chunks persist |
| Redis ARQ worker in production mode | Scaffolded; local uses in-memory queue + optional in-process worker |
| Live GitHub comments | Dry-run by default; set `GITHUB_DRY_RUN=0` plus app credentials to post |

Good learning / portfolio project for **agentic workflows, HITL, and production-minded backend design**. Live Groq + Gemini embeddings and Supabase persistence are wired. GitHub comment posting stays dry-run until you add app credentials.

---

## Invariants worth remembering

1. Ingress: HMAC → idempotency → enqueue → 200 (no inline LLM)  
2. Four specialists only; Findings must be schema-valid  
3. No specialist call without retrieval context (or explicit empty-context escalate)  
4. Every important action → `agent_events`  
5. Auto-post only if confident **and** non-CRITICAL  
6. BudgetGuard before every LLM call  

---

## License / learning use

Built as a learning / portfolio system for multi-agent PR review. Adapt freely for your own experiments; add real scanners/evals before trusting auto-post on critical repos.
