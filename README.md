# ai-pr-review-agent

Selective AI pull-request review: four grounded specialists (security, quality, tests, docs),
merged by an aggregator, gated by confidence-weighted HITL, with every action on one Supabase
events spine.

## Status

Application skeleton **implemented** (M1–M9). Wire real OpenAI/GitHub/Supabase credentials for live runs.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env

# Demo M1
cd backend && python -c "from models.findings import Finding; from core.workflow_engine import WorkflowEngine; print('ok')"

# Backend tests
cd backend && pytest -q
python -m evaluation.regression_gate --fixture evaluation/golden

# API
cd backend && uvicorn api.app:app --reload --app-dir .

# Frontend
cd frontend && npm install && npm run dev
```

## Design locks

| ADR | Decision |
|-----|----------|
| 001 | LangGraph now; Temporal behind `workflow_engine` if scale demands |
| 002 | Modular monolith, inward-only deps |
| 003 | Supabase = memory + truth + time (Redis = queue only) |
| 004 | BudgetGuard hard-blocks on daily spend |

## Env

See `.env.example`. Never commit secrets.

## Layout

- `backend/` — FastAPI, LangGraph orchestrator, specialists, HITL, retrieval, events
- `frontend/` — Next.js ops dashboard (reviews / HITL / trace / cost)
- `scripts/migrations/` — Supabase SQL spine
- `.genesis/` — plan, ADRs, wiki
