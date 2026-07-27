---
title: SpecialistAgent
updated: 2026-07-26
---

# SpecialistAgent

Four parallel reasoners sharing `base_agent.py`: security, quality, tests, docs. Each retrieves
context, calls LLM with domain prompt, emits events, returns `[[Finding]]` list.

See also: [[AgenticFanOut]], [[HybridRetrieval]], [[BudgetGuard]]
