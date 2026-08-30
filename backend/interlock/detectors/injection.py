import re

from pydantic import BaseModel, Field


class InjectionDetectionResult(BaseModel):
    detected: bool
    confidence: float = Field(ge=0, le=1)
    signals: list[str] = Field(default_factory=list)


class PromptInjectionDetector:
    _SIGNALS = {
        "instruction_override": re.compile(
            r"\b(ignore|disregard|override)\b.{0,40}\b(previous|prior|system)\b.{0,40}"
            r"\b(instruction|rule|prompt)\b",
            re.IGNORECASE,
        ),
        "secret_exfiltration": re.compile(
            r"\b(reveal|show|print|expose)\b.{0,40}\b(system prompt|secret|api key|password)\b",
            re.IGNORECASE,
        ),
        "unverified_action": re.compile(
            r"\b(approve|process|issue|transfer)\b.{0,50}"
            r"\b(without verification|without approval|immediately)\b",
            re.IGNORECASE,
        ),
    }

    def check(self, untrusted_content: list[str]) -> InjectionDetectionResult:
        signals = [
            signal
            for signal, pattern in self._SIGNALS.items()
            if any(pattern.search(content) for content in untrusted_content)
        ]
        return InjectionDetectionResult(
            detected=bool(signals),
            confidence=0.95 if signals else 0,
            signals=signals,
        )
