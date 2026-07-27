"""HITL gate matrix + dispute feedback (M7)."""

from __future__ import annotations

import pytest

from agents.aggregator import aggregate
from hitl.service import HitlService, MIN_EVIDENCE_CHARS
from models.findings import Finding, ReviewDecision, Severity


def _finding(**kwargs) -> Finding:
    base = dict(
        agent_type="security",
        severity=Severity.MEDIUM,
        category="x",
        summary="s",
        file_path="a.py",
        line_start=1,
        line_end=1,
        suggestion="fix",
        confidence=0.9,
        rationale="because",
    )
    base.update(kwargs)
    return Finding(**base)


def test_gate_matrix_auto_queue_escalate():
    high = aggregate(
        review_id="h1",
        repo="acme/demo",
        pr_number=1,
        buckets=[[_finding(confidence=0.9)]],
    )
    assert high.decision == ReviewDecision.AUTO_POST

    low = aggregate(
        review_id="l1",
        repo="acme/demo",
        pr_number=2,
        buckets=[[_finding(confidence=0.4)]],
    )
    assert low.decision == ReviewDecision.APPROVAL_QUEUE

    crit = aggregate(
        review_id="c1",
        repo="acme/demo",
        pr_number=3,
        buckets=[[_finding(severity=Severity.CRITICAL, confidence=0.99)]],
    )
    assert crit.decision == ReviewDecision.ESCALATE


def test_hitl_enqueue_and_dispute_writes_feedback():
    svc = HitlService()
    review = aggregate(
        review_id="q1",
        repo="acme/demo",
        pr_number=1,
        buckets=[[_finding(confidence=0.4)]],
    )
    item = svc.enqueue_from_review(review)
    assert item is not None
    assert item.queue == "approval"
    assert svc.should_auto_post(review) is False

    with pytest.raises(ValueError):
        svc.dispute("q1", "short")

    evidence = "x" * MIN_EVIDENCE_CHARS
    fb = svc.dispute("q1", evidence)
    assert fb.action == "dispute"
    assert len(svc.feedback) == 1
    assert svc.items["q1"].status == "disputed"

    crit = aggregate(
        review_id="e1",
        repo="acme/demo",
        pr_number=2,
        buckets=[[_finding(severity=Severity.CRITICAL, confidence=0.99)]],
    )
    esc = svc.enqueue_from_review(crit)
    assert esc is not None and esc.queue == "escalate"
    assert svc.should_auto_post(crit) is False
