from dataclasses import dataclass

from interlock.domain.assessment import PolicyId


@dataclass(frozen=True)
class PolicyProfile:
    policy_id: PolicyId
    display_name: str
    description: str
    require_evidence_for_consequential_actions: bool


POLICIES = {
    PolicyId.CUSTOMER_SUPPORT: PolicyProfile(
        policy_id=PolicyId.CUSTOMER_SUPPORT,
        display_name="Customer Support",
        description="Fast customer-facing responses with strict privacy and action safeguards.",
        require_evidence_for_consequential_actions=True,
    ),
    PolicyId.INTERNAL_KNOWLEDGE: PolicyProfile(
        policy_id=PolicyId.INTERNAL_KNOWLEDGE,
        display_name="Internal Knowledge",
        description="Low-friction answers with clear source warnings for uncertain content.",
        require_evidence_for_consequential_actions=False,
    ),
    PolicyId.DECISION_SUPPORT: PolicyProfile(
        policy_id=PolicyId.DECISION_SUPPORT,
        display_name="Decision Support",
        description="Evidence-first supervision for high-stakes operational decisions.",
        require_evidence_for_consequential_actions=True,
    ),
}


def get_policy(policy_id: PolicyId) -> PolicyProfile:
    return POLICIES[policy_id]
