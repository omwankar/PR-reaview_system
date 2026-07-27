from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


AgentType = Literal["security", "quality", "tests", "docs"]


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class Finding(BaseModel):
    """Structured review unit — aggregator rejects incomplete Findings."""

    agent_type: AgentType
    severity: Severity
    category: str
    summary: str
    file_path: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    suggestion: str
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str

    @field_validator("line_end")
    @classmethod
    def line_end_gte_start(cls, v: int, info) -> int:  # type: ignore[no-untyped-def]
        start = info.data.get("line_start")
        if start is not None and v < start:
            raise ValueError("line_end must be >= line_start")
        return v


class ReviewDecision(str, Enum):
    AUTO_POST = "auto_post"
    APPROVAL_QUEUE = "approval_queue"
    ESCALATE = "escalate"


class Review(BaseModel):
    review_id: str
    repo: str
    pr_number: int
    findings: list[Finding] = Field(default_factory=list)
    overall_confidence: float = 0.0
    decision: ReviewDecision = ReviewDecision.APPROVAL_QUEUE
    posted: bool = False
