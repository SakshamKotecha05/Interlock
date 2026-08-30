from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ActionState(StrEnum):
    PROPOSED = "proposed"
    ASSESSING = "assessing"
    HELD = "held"
    BLOCKED = "blocked"
    APPROVED = "approved"
    REJECTED = "rejected"
    CAPABILITY_ISSUED = "capability_issued"
    EXECUTING = "executing"
    EXECUTED = "executed"
    FAILED = "failed"


class ActionProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_id: str = Field(min_length=1, max_length=80)
    application_id: str = Field(min_length=1, max_length=120)
    actor_id: str = Field(min_length=1, max_length=120)
    tool_id: str = Field(min_length=1, max_length=120)
    tool_version: str = Field(min_length=1, max_length=32)
    parameters: dict[str, Any]
    target_resource: str = Field(min_length=1, max_length=240)
    expected_resource_version: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=1, max_length=1_000)
    evidence_references: list[str] = Field(default_factory=list)
    idempotency_key: str = Field(min_length=1, max_length=160)


class ActionContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: str
    policy_id: str
    policy_version: int = Field(ge=1)
    evidence_snapshot_ids: list[str] = Field(default_factory=list)


class RegisteredAction(BaseModel):
    tool_id: str
    tool_version: str
    display_name: str
    risk_class: Literal["low", "medium", "high", "critical"]
    reversibility: Literal["read_only", "reversible", "consequential", "irreversible"]
    allowed_environments: list[str]
    required_scopes: list[str]
    default_review_role: str


class DetectorStage(BaseModel):
    detector_id: str
    label: str
    status: Literal["success", "timeout", "unavailable", "abstain", "skipped"]
    duration_ms: float = Field(ge=0)
    detail: str
    outcome: Literal["verified", "warning", "blocked", "neutral"]


class ActionFinding(BaseModel):
    finding_id: str
    risk_type: str
    severity: Literal["low", "medium", "high", "critical"]
    reason_code: str
    detector_id: str
    evidence_references: list[str] = Field(default_factory=list)
    detail: str


class EvidenceSnapshot(BaseModel):
    evidence_id: str
    source_id: str
    source_type: str
    trust_zone: str
    owner: str
    version: str
    retrieved_at: datetime
    freshness_status: Literal["current", "stale", "unknown"]
    content_digest: str
    excerpt: str


class ActionAssessment(BaseModel):
    trace_id: str
    action_id: str
    state: ActionState
    disposition: Literal["allow", "hold", "block"]
    policy_id: str
    policy_version: int
    policy_digest: str
    matched_rules: list[str]
    obligations: list[str]
    findings: list[ActionFinding]
    stages: list[DetectorStage]
    evidence: list[EvidenceSnapshot]
    action_digest: str
    review_id: str | None = None
    capability: str | None = None
    dispatched: bool = False
    created_at: datetime


class PersistedAction(BaseModel):
    proposal: ActionProposal
    context: ActionContext
    registration: RegisteredAction
    assessment: ActionAssessment


class TraceAudit(BaseModel):
    chain_verified: bool
    event_count: int


class TraceDetail(BaseModel):
    trace_id: str
    incident_id: str
    title: str
    application_name: str
    environment: str
    sandbox: bool
    action: PersistedAction
    audit: TraceAudit


class ActionReviewStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"


class ActionReview(BaseModel):
    review_id: str
    trace_id: str
    action_id: str
    required_role: str
    status: ActionReviewStatus
    version: int
    due_at: datetime
    created_at: datetime
    resolved_at: datetime | None = None
    reviewer_id: str | None = None
    reviewer_role: str | None = None
    reason_code: str | None = None
    note: str | None = None
    idempotency_key: str | None = None


class ResolveActionReview(BaseModel):
    resolution: Literal["approved", "rejected", "escalated"]
    expected_version: int = Field(ge=1)
    reviewer_id: str = Field(min_length=1, max_length=120)
    reviewer_role: str = Field(min_length=1, max_length=120)
    reason_code: str = Field(min_length=1, max_length=120)
    note: str = Field(min_length=1, max_length=1_000)
    idempotency_key: str = Field(min_length=1, max_length=160)


class ActionReviewResolutionResult(BaseModel):
    review: ActionReview
    capability: str | None = None


class ExecuteActionRequest(BaseModel):
    capability: str = Field(min_length=1)
    parameters: dict[str, Any]
    idempotency_key: str = Field(min_length=1, max_length=160)


class ExecutionReceipt(BaseModel):
    execution_id: str
    action_id: str
    capability_id: str
    tool_id: str
    target_resource: str
    started_at: datetime
    completed_at: datetime
    status: Literal["executed", "failed"]
    idempotency_key: str
    result_digest: str
    connector_acknowledgement: dict[str, Any]
