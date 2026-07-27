"""FastAPI application — webhook ingress + HITL + dashboard APIs."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.dashboard_router import router as dashboard_router
from api.hitl_router import router as hitl_router
from webhook_receiver.router import router as webhook_router

app = FastAPI(title="ai-pr-review-agent", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(webhook_router)
app.include_router(hitl_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
