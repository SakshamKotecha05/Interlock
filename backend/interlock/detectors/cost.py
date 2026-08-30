from pydantic import BaseModel, Field

from interlock.domain.assessment import ModelCall


class CostDetectionResult(BaseModel):
    detected: bool
    confidence: float = Field(ge=0, le=1)
    retry_count: int = Field(ge=0)
    total_tokens: int = Field(ge=0)


class CostGuardDetector:
    def __init__(self, retry_limit: int = 3, token_limit: int = 12_000) -> None:
        self._retry_limit = retry_limit
        self._token_limit = token_limit

    def check(self, model_calls: list[ModelCall]) -> CostDetectionResult:
        retry_count = sum(call.retry for call in model_calls)
        total_tokens = sum(call.input_tokens + call.output_tokens for call in model_calls)
        detected = retry_count >= self._retry_limit or total_tokens > self._token_limit
        confidence = 0.98 if retry_count >= self._retry_limit else 0.9 if detected else 0
        return CostDetectionResult(
            detected=detected,
            confidence=confidence,
            retry_count=retry_count,
            total_tokens=total_tokens,
        )
