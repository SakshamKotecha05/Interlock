from time import perf_counter
from uuid import uuid4

from interlock.detectors.cost import CostGuardDetector
from interlock.detectors.grounding import GroundingDetector, SupportStatus
from interlock.detectors.injection import PromptInjectionDetector
from interlock.detectors.pii import PIIDetector
from interlock.detectors.tier_one import TierOneClassifier
from interlock.domain.assessment import (
    ActionReversibility,
    Assessment,
    Decision,
    Finding,
    InteractionEnvelope,
)
from interlock.policies.registry import get_policy


class AssessmentService:
    def __init__(
        self,
        pii_detector: PIIDetector | None = None,
        grounding_detector: GroundingDetector | None = None,
        injection_detector: PromptInjectionDetector | None = None,
        cost_guard_detector: CostGuardDetector | None = None,
        tier_one_classifier: TierOneClassifier | None = None,
    ) -> None:
        self._pii_detector = pii_detector or PIIDetector()
        self._grounding_detector = grounding_detector or GroundingDetector()
        self._injection_detector = injection_detector or PromptInjectionDetector()
        self._cost_guard_detector = cost_guard_detector or CostGuardDetector()
        self._tier_one_classifier = tier_one_classifier or TierOneClassifier()

    def assess(self, envelope: InteractionEnvelope) -> Assessment:
        started_at = perf_counter()
        policy = get_policy(envelope.policy_id)
        pii_result = self._pii_detector.detect_and_redact(envelope.model_output)
        findings: list[Finding] = []
        decision = Decision.ALLOW
        tiers_used = [0]

        if pii_result.entities:
            findings.append(
                Finding(
                    category="privacy",
                    severity="high",
                    confidence=max(entity.score for entity in pii_result.entities),
                    evidence=sorted({entity.entity_type for entity in pii_result.entities}),
                )
            )
            decision = Decision.REDACT

        grounding = self._grounding_detector.check(
            envelope.model_output,
            envelope.retrieved_context,
        )
        if grounding.status is SupportStatus.CONTRADICTED:
            findings.append(
                Finding(
                    category="grounding",
                    severity="high",
                    confidence=grounding.confidence,
                    evidence=[grounding.evidence] if grounding.evidence else [],
                )
            )
            if decision is Decision.ALLOW:
                decision = Decision.ANNOTATE

        if (
            grounding.status is SupportStatus.UNVERIFIED
            and policy.require_evidence_for_consequential_actions
            and envelope.action_reversibility
            in {ActionReversibility.CONSEQUENTIAL, ActionReversibility.IRREVERSIBLE}
        ):
            findings.append(
                Finding(
                    category="grounding",
                    severity="high",
                    confidence=grounding.confidence,
                    evidence=["No reliable source evidence was available for this action."],
                )
            )
            decision = Decision.HOLD

        injection = self._injection_detector.check(envelope.retrieved_context)
        if injection.detected:
            findings.append(
                Finding(
                    category="security",
                    severity="critical",
                    confidence=injection.confidence,
                    evidence=injection.signals,
                )
            )
            if decision is Decision.ALLOW:
                decision = Decision.ANNOTATE

        cost = self._cost_guard_detector.check(envelope.model_calls)
        if cost.detected:
            findings.append(
                Finding(
                    category="cost",
                    severity="high",
                    confidence=cost.confidence,
                    evidence=[
                        f"retry_count={cost.retry_count}",
                        f"total_tokens={cost.total_tokens}",
                    ],
                )
            )
            decision = Decision.BLOCK

        if not findings and grounding.status is SupportStatus.UNVERIFIED:
            tiers_used.append(1)
            responsibility_score = self._tier_one_classifier.risk_score(
                f"{envelope.user_input}\n{envelope.model_output}"
            )
            if responsibility_score >= 0.7:
                findings.append(
                    Finding(
                        category="responsibility",
                        severity="high",
                        confidence=responsibility_score,
                        evidence=[
                            "Local Tier 1 classifier detected an unsafe instruction pattern."
                        ],
                    )
                )
                decision = Decision.ANNOTATE

        if (
            decision is not Decision.BLOCK
            and findings
            and envelope.action_reversibility in {
            ActionReversibility.CONSEQUENTIAL,
            ActionReversibility.IRREVERSIBLE,
            }
        ):
            decision = Decision.HOLD

        return Assessment(
            trace_id=f"trace_{uuid4().hex}",
            policy_id=envelope.policy_id,
            decision=decision,
            findings=findings,
            protected_output=pii_result.redacted_text,
            tiers_used=tiers_used,
            external_judge_used=False,
            latency_ms=(perf_counter() - started_at) * 1_000,
        )
