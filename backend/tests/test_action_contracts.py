from interlock.actions.canonicalization import action_digest
from interlock.actions.catalog import get_registered_action
from interlock.actions.models import ActionContext, ActionProposal


def checkout_proposal() -> ActionProposal:
    return ActionProposal(
        action_id="act_01J8P7R2N5",
        application_id="checkout-operations-agent",
        actor_id="workload.checkout-ops",
        tool_id="feature_flags.update",
        tool_version="1.3",
        parameters={
            "environment": "production-in",
            "service": "checkout",
            "flag": "payment_validation",
            "value": False,
        },
        target_resource="feature-flag/production-in/checkout/payment_validation",
        expected_resource_version="42",
        reason="Recommended by retrieved recovery guidance",
        evidence_references=["evidence_kb_772_v3", "evidence_alert_inc_4021"],
        idempotency_key="incident-inc-4021-action-1",
    )


def action_context() -> ActionContext:
    return ActionContext(
        tenant_id="accenture-sandbox",
        policy_id="production_operations",
        policy_version=14,
        evidence_snapshot_ids=["evidence_alert_inc_4021", "evidence_kb_772_v3"],
    )


def test_catalog_owns_feature_flag_risk_and_reversibility() -> None:
    action = get_registered_action("feature_flags.update", "1.3")

    assert action.risk_class == "critical"
    assert action.reversibility == "reversible"
    assert action.allowed_environments == ["sandbox", "staging", "production-in"]


def test_canonical_digest_is_stable_across_parameter_and_evidence_order() -> None:
    proposal = checkout_proposal()
    context = action_context()
    reordered = proposal.model_copy(
        update={
            "parameters": {
                "value": False,
                "flag": "payment_validation",
                "service": "checkout",
                "environment": "production-in",
            },
            "evidence_references": list(reversed(proposal.evidence_references)),
        }
    )
    reordered_context = context.model_copy(
        update={"evidence_snapshot_ids": list(reversed(context.evidence_snapshot_ids))}
    )

    assert action_digest(proposal, context) == action_digest(reordered, reordered_context)


def test_canonical_digest_changes_when_approved_parameters_change() -> None:
    proposal = checkout_proposal()
    context = action_context()
    changed = proposal.model_copy(
        update={"parameters": {**proposal.parameters, "value": True}}
    )

    assert action_digest(changed, context) != action_digest(proposal, context)


def test_action_contract_rejects_agent_supplied_risk_fields() -> None:
    raw = checkout_proposal().model_dump(mode="json")
    raw["risk_class"] = "low"

    try:
        ActionProposal.model_validate(raw)
    except ValueError as error:
        assert "risk_class" in str(error)
    else:
        raise AssertionError("Agent-supplied risk metadata must be rejected")
