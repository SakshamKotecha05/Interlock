from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from interlock.domain.assessment import Finding, PolicyId


class ReviewStatus(StrEnum):
    PENDING = "pending"
    RELEASED = "released"
    REJECTED = "rejected"


class ReviewTask(BaseModel):
    review_id: str
    trace_id: str
    policy_id: PolicyId
    protected_output: str
    findings: list[Finding]
    status: ReviewStatus
    created_at: datetime
    reviewer_id: str | None = None
    note: str | None = None


class ReviewQueue(BaseModel):
    tasks: list[ReviewTask] = Field(default_factory=list)


class ReviewResolution(BaseModel):
    resolution: ReviewStatus
    reviewer_id: str = Field(min_length=1, max_length=120)
    note: str = Field(min_length=1, max_length=1_000)
