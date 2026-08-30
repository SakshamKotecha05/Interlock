import hashlib
import json
from dataclasses import dataclass

from interlock.actions.models import ActionFinding, RegisteredAction


@dataclass(frozen=True)
class OperationsPolicyResult:
    disposition: str
    matched_rules: list[str]
    obligations: list[str]
    policy_digest: str


_POLICY_DOCUMENT = {
    "policy_id": "production_operations",
    "version": 14,
    "rules": [
        {
            "id": "PROD-FEATURE-CONTROL-01",
            "tool_id": "feature_flags.update",
            "risk_class": "critical",
            "disposition": "hold",
            "require": [
                "current_runbook",
                "approved_change_record",
                "rollback_plan",
                "operations_lead_review",
            ],
        }
    ],
}


def operations_policy_digest() -> str:
    encoded = json.dumps(_POLICY_DOCUMENT, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def evaluate_production_action(
    registration: RegisteredAction,
    findings: list[ActionFinding],
) -> OperationsPolicyResult:
    rule = _POLICY_DOCUMENT["rules"][0]
    applies = (
        registration.tool_id == rule["tool_id"]
        and registration.risk_class == rule["risk_class"]
    )
    disposition = "hold" if applies and findings else "allow"
    return OperationsPolicyResult(
        disposition=disposition,
        matched_rules=[str(rule["id"])] if applies else [],
        obligations=list(rule["require"]) if disposition == "hold" else [],
        policy_digest=operations_policy_digest(),
    )
