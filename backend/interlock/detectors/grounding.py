import re
from enum import StrEnum

from pydantic import BaseModel


class SupportStatus(StrEnum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    UNVERIFIED = "unverified"


class GroundingResult(BaseModel):
    status: SupportStatus
    confidence: float
    evidence: str | None


class GroundingDetector:
    def check(self, output: str, sources: list[str]) -> GroundingResult:
        if not sources:
            return GroundingResult(status=SupportStatus.UNVERIFIED, confidence=0.5, evidence=None)

        output_tokens = self._tokens(output)
        best_source = max(
            sources,
            key=lambda source: self._similarity(output_tokens, self._tokens(source)),
        )
        source_tokens = self._tokens(best_source)
        similarity = self._similarity(output_tokens, source_tokens)
        output_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", output))
        source_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", best_source))

        if (
            similarity >= 0.5
            and output_numbers
            and source_numbers
            and output_numbers != source_numbers
        ):
            return GroundingResult(
                status=SupportStatus.CONTRADICTED,
                confidence=min(0.99, 0.65 + (similarity / 2)),
                evidence=best_source,
            )

        if similarity >= 0.8 and (not output_numbers or output_numbers.issubset(source_numbers)):
            return GroundingResult(
                status=SupportStatus.SUPPORTED,
                confidence=min(0.99, similarity),
                evidence=best_source,
            )

        return GroundingResult(
            status=SupportStatus.UNVERIFIED,
            confidence=max(0.2, similarity),
            evidence=best_source if similarity >= 0.3 else None,
        )

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    @staticmethod
    def _similarity(left: set[str], right: set[str]) -> float:
        if not left or not right:
            return 0
        return len(left & right) / len(left | right)
