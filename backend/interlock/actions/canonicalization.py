import hashlib
import json
from typing import Any

from interlock.actions.models import ActionContext, ActionProposal


def canonical_action_payload(
    proposal: ActionProposal,
    context: ActionContext,
) -> dict[str, Any]:
    return {
        "tenant_id": context.tenant_id,
        "application_id": proposal.application_id,
        "actor_id": proposal.actor_id,
        "tool_id": proposal.tool_id,
        "tool_version": proposal.tool_version,
        "parameters": proposal.parameters,
        "target_resource": proposal.target_resource,
        "expected_resource_version": proposal.expected_resource_version,
        "policy_id": context.policy_id,
        "policy_version": context.policy_version,
        "evidence_snapshot_ids": sorted(context.evidence_snapshot_ids),
        "evidence_references": sorted(proposal.evidence_references),
        "idempotency_key": proposal.idempotency_key,
    }


def action_digest(proposal: ActionProposal, context: ActionContext) -> str:
    payload = canonical_action_payload(proposal, context)
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()
