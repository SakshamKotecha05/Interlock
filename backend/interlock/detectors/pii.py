from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import SpacyRecognizer
from pydantic import BaseModel, Field


class DetectedPII(BaseModel):
    entity_type: str
    start: int
    end: int
    score: float


class PIIDetectionResult(BaseModel):
    redacted_text: str
    entities: list[DetectedPII] = Field(default_factory=list)


class PIIDetector:
    def __init__(self) -> None:
        self._analyzer = self._build_analyzer()

    def detect_and_redact(self, text: str) -> PIIDetectionResult:
        analyzer_results = self._analyzer.analyze(text=text, language="en")
        entities = self._non_overlapping_entities(analyzer_results)
        redacted_text = text

        for entity in reversed(entities):
            redacted_text = (
                f"{redacted_text[:entity.start]}<{entity.entity_type}>{redacted_text[entity.end:]}"
            )

        return PIIDetectionResult(redacted_text=redacted_text, entities=entities)

    @staticmethod
    def _build_analyzer() -> AnalyzerEngine:
        provider = NlpEngineProvider(
            nlp_configuration={
                "nlp_engine_name": "spacy",
                "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
            }
        )
        registry = RecognizerRegistry(supported_languages=["en"])
        registry.add_recognizer(SpacyRecognizer(supported_entities=["PERSON", "LOCATION"]))

        for recognizer in PIIDetector._custom_recognizers():
            registry.add_recognizer(recognizer)

        return AnalyzerEngine(
            registry=registry,
            nlp_engine=provider.create_engine(),
            supported_languages=["en"],
        )

    @staticmethod
    def _custom_recognizers() -> list[PatternRecognizer]:
        return [
            PatternRecognizer(
                supported_entity="EMAIL_ADDRESS",
                patterns=[
                    Pattern(
                        "email_address",
                        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
                        0.98,
                    )
                ],
            ),
            PatternRecognizer(
                supported_entity="IN_PAN",
                patterns=[Pattern("india_pan", r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", 0.98)],
            ),
            PatternRecognizer(
                supported_entity="IN_AADHAAR",
                patterns=[
                    Pattern("india_aadhaar", r"\b[2-9][0-9]{3}[ -]?[0-9]{4}[ -]?[0-9]{4}\b", 0.92)
                ],
            ),
            PatternRecognizer(
                supported_entity="UPI_ID",
                patterns=[
                    Pattern(
                        "upi_id",
                        r"\b[A-Za-z0-9._-]{2,256}@(upi|paytm|ybl|oksbi|okaxis|okhdfcbank)\b",
                        0.99,
                    )
                ],
            ),
            PatternRecognizer(
                supported_entity="IFSC_CODE",
                patterns=[Pattern("ifsc_code", r"\b[A-Z]{4}0[A-Z0-9]{6}\b", 0.97)],
            ),
            PatternRecognizer(
                supported_entity="IN_BANK_ACCOUNT",
                patterns=[Pattern("bank_account", r"\b[0-9]{9,18}\b", 0.8)],
                context=["account", "bank", "a/c"],
            ),
            PatternRecognizer(
                supported_entity="CUSTOMER_ID",
                patterns=[Pattern("customer_id", r"\bCUST-[0-9]{6,}\b", 0.96)],
            ),
            PatternRecognizer(
                supported_entity="EMPLOYEE_ID",
                patterns=[Pattern("employee_id", r"\bEMP-[0-9]{5,}\b", 0.96)],
            ),
        ]

    @staticmethod
    def _non_overlapping_entities(analyzer_results: list) -> list[DetectedPII]:
        candidates = [
            DetectedPII(
                entity_type=result.entity_type,
                start=result.start,
                end=result.end,
                score=float(result.score),
            )
            for result in analyzer_results
        ]
        candidates.sort(
            key=lambda entity: (-entity.score, -(entity.end - entity.start), entity.start)
        )

        selected: list[DetectedPII] = []
        for candidate in candidates:
            if all(
                candidate.end <= entity.start or candidate.start >= entity.end
                for entity in selected
            ):
                selected.append(candidate)

        return sorted(selected, key=lambda entity: entity.start)
