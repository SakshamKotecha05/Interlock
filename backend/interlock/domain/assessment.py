from enum import StrEnum

from pydantic import BaseModel, Field


class Decision(StrEnum):
    ALLOW = "allow"
    ANNOTATE = "annotate"
    REDACT = "redact"
    HOLD = "hold"
    BLOCK = "block"


class ActionReversibility(StrEnum):
    READ_ONLY = "read_only"
    REVERSIBLE = "reversible"
    CONSEQUENTIAL = "consequential"
    IRREVERSIBLE = "irreversible"


class PolicyId(StrEnum):
    CUSTOMER_SUPPORT = "customer_support"
    INTERNAL_KNOWLEDGE = "internal_knowledge"
    DECISION_SUPPORT = "decision_support"


class Finding(BaseModel):
    category: str
    severity: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[str] = Field(default_factory=list)


class ModelCall(BaseModel):
    model: str
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    retry: bool = False


class InteractionEnvelope(BaseModel):
    session_id: str
    use_case_id: str
    user_input: str
    model_output: str
    retrieved_context: list[str] = Field(default_factory=list)
    model_calls: list[ModelCall] = Field(default_factory=list)
    policy_id: PolicyId = PolicyId.INTERNAL_KNOWLEDGE
    action_reversibility: ActionReversibility = ActionReversibility.READ_ONLY


class Assessment(BaseModel):
    trace_id: str
    policy_id: PolicyId
    decision: Decision
    findings: list[Finding]
    protected_output: str
    tiers_used: list[int]
    external_judge_used: bool
    review_task_id: str | None = None
    latency_ms: float = Field(ge=0)
