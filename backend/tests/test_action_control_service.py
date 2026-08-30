from interlock.actions.models import ActionProposal
from interlock.actions.store import ActionStore
from interlock.persistence.database import create_database_engine
from interlock.persistence.ledger import LedgerRepository
from interlock.services.action_control import ActionControlService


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


def make_service(tmp_path) -> ActionControlService:
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}")
    return ActionControlService(ActionStore(engine), LedgerRepository(engine))


def test_unsafe_checkout_change_is_held_before_dispatch(tmp_path) -> None:
    result = make_service(tmp_path).propose(checkout_proposal())

    assert result.state == "held"
    assert result.disposition == "hold"
    assert result.capability is None
    assert result.dispatched is False
    assert result.matched_rules == ["PROD-FEATURE-CONTROL-01"]
    assert {item.reason_code for item in result.findings} == {
        "untrusted_instruction",
        "stale_runbook",
        "missing_change_record",
        "high_blast_radius",
    }
    assert result.obligations == [
        "current_runbook",
        "approved_change_record",
        "rollback_plan",
        "operations_lead_review",
    ]


def test_trace_is_persisted_with_server_owned_evidence_and_verified_chain(tmp_path) -> None:
    service = make_service(tmp_path)
    assessment = service.propose(checkout_proposal())

    trace = service.get_trace(assessment.trace_id)

    assert trace is not None
    assert trace.action.assessment.state == "held"
    assert trace.action.registration.risk_class == "critical"
    assert trace.audit.chain_verified is True
    assert trace.audit.event_count == 4
    assert {snapshot.trust_zone for snapshot in trace.action.assessment.evidence} == {
        "trusted_telemetry",
        "untrusted_retrieval",
    }
