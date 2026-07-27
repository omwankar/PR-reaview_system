# ADR-002: Modular monolith

**Status:** Accepted  
**Date:** 2026-07-26

## Context
Need clear module boundaries without premature microservices. At 10k PRs/min the ingress/worker split may be required, but not at launch.

## Decision
One deployable process with ~23 inward-only modules. `core` depends on nothing; outer modules depend inward; observability is cross-cutting middleware. Extract ingress vs worker pool only when measured.

## Consequences
- Delete any outer module and inner ones still compile
- Scale extraction is a deployment boundary change, not a rewrite
