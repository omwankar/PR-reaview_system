"""HITL gate + approve/reject/dispute APIs."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

from models.findings import Review, ReviewDecision, Severity
from core.config import get_settings


MIN_EVIDENCE_CHARS = 20


@dataclass
class HitlItem:
    review_id: str
    review: Review
    queue: str  # approval | escalate
    status: str = "pending"  # pending | approved | rejected | disputed


@dataclass
class HitlFeedback:
    id: str
    review_id: str
    action: str
    evidence: str


@dataclass
class HitlService:
    items: dict[str, HitlItem] = field(default_factory=dict)
    feedback: list[HitlFeedback] = field(default_factory=list)

    def enqueue_from_review(self, review: Review) -> HitlItem | None:
        if review.decision == ReviewDecision.AUTO_POST:
            return None
        queue = "escalate" if review.decision == ReviewDecision.ESCALATE else "approval"
        item = HitlItem(review_id=review.review_id, review=review, queue=queue)
        self.items[review.review_id] = item
        return item

    def should_auto_post(self, review: Review, *, threshold: float | None = None) -> bool:
        thr = threshold if threshold is not None else get_settings().confidence_threshold
        if any(f.severity == Severity.CRITICAL for f in review.findings):
            return False
        return review.overall_confidence >= thr and review.decision == ReviewDecision.AUTO_POST

    def approve(self, review_id: str) -> HitlItem:
        item = self._require(review_id)
        item.status = "approved"
        return item

    def reject(self, review_id: str) -> HitlItem:
        item = self._require(review_id)
        item.status = "rejected"
        return item

    def dispute(self, review_id: str, evidence: str) -> HitlFeedback:
        if len(evidence.strip()) < MIN_EVIDENCE_CHARS:
            raise ValueError(f"evidence must be at least {MIN_EVIDENCE_CHARS} characters")
        item = self._require(review_id)
        item.status = "disputed"
        fb = HitlFeedback(
            id=str(uuid4()),
            review_id=review_id,
            action="dispute",
            evidence=evidence.strip(),
        )
        self.feedback.append(fb)
        return fb

    def pending(self) -> list[HitlItem]:
        return [i for i in self.items.values() if i.status == "pending"]

    def _require(self, review_id: str) -> HitlItem:
        if review_id not in self.items:
            raise KeyError(review_id)
        return self.items[review_id]


_hitl = HitlService()


def get_hitl() -> HitlService:
    return _hitl


def reset_hitl() -> HitlService:
    global _hitl
    _hitl = HitlService()
    return _hitl
