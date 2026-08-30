from pydantic import BaseModel, Field


class DashboardSummary(BaseModel):
    total_interactions: int = Field(ge=0)
    decision_counts: dict[str, int] = Field(default_factory=dict)
    tier_zero_rate: float = Field(ge=0, le=1)
    pending_reviews: int = Field(ge=0)
    average_latency_ms: float = Field(ge=0)
