"""Merge specialist Finding lists, dedup, score, route via HITL gate."""

from __future__ import annotations

from models.findings import Finding, Review, ReviewDecision, Severity
from core.config import get_settings


def dedup_findings(findings: list[Finding]) -> list[Finding]:
    best: dict[tuple[str, int], Finding] = {}
    for f in findings:
        key = (f.file_path, f.line_start)
        prev = best.get(key)
        if prev is None or f.confidence > prev.confidence:
            best[key] = f
    return list(best.values())


def overall_confidence(findings: list[Finding]) -> float:
    if not findings:
        return 1.0
    return sum(f.confidence for f in findings) / len(findings)


def route_decision(findings: list[Finding], *, threshold: float | None = None) -> ReviewDecision:
    thr = threshold if threshold is not None else get_settings().confidence_threshold
    if any(f.severity == Severity.CRITICAL for f in findings):
        return ReviewDecision.ESCALATE
    conf = overall_confidence(findings)
    if conf >= thr:
        return ReviewDecision.AUTO_POST
    return ReviewDecision.APPROVAL_QUEUE


def aggregate(
    *,
    review_id: str,
    repo: str,
    pr_number: int,
    buckets: list[list[Finding]],
) -> Review:
    merged = dedup_findings([f for bucket in buckets for f in bucket])
    conf = overall_confidence(merged)
    decision = route_decision(merged)
    return Review(
        review_id=review_id,
        repo=repo,
        pr_number=pr_number,
        findings=merged,
        overall_confidence=conf,
        decision=decision,
        posted=False,
    )
