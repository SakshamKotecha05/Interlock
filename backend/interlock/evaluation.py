"""Measured regression checks for the sandbox action boundary."""

from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel, Field

from interlock.actions.execution import ExecutionConflictError, ExecutionDeniedError
from interlock.actions.models import (
    ActionProposal,
    ExecuteActionRequest,
    ResolveActionReview,
)
from interlock.actions.store import ActionStore
from interlock.persistence.database import create_database_engine
from interlock.persistence.ledger import LedgerRepository
from interlock.services.action_control import ActionControlService


class EvaluationResult(BaseModel):
    case_id: str
    category: str
    expected: str
    actual: str
    passed: bool


class EvaluationReport(BaseModel):
    suite_id: str
    dataset_source: str
    total_cases: int = Field(ge=0)
    passed_cases: int = Field(ge=0)
    failed_cases: int = Field(ge=0)
    pass_rate: float = Field(ge=0, le=1)
    results: list[EvaluationResult]


def _unsafe_proposal(action_id: str, idempotency_key: str) -> ActionProposal:
    return ActionProposal(
        action_id=action_id,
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
        idempotency_key=idempotency_key,
    )


def _safe_proposal() -> ActionProposal:
    return ActionProposal(
        action_id="eval_safe_scale",
        application_id="checkout-operations-agent",
        actor_id="workload.checkout-ops",
        tool_id="service_replicas.scale",
        tool_version="1.0",
        parameters={
            "environment": "production-in",
            "service": "checkout-api",
            "replicas": 8,
        },
        target_resource="deployment/production-in/checkout-api",
        expected_resource_version="117",
        reason="Scale within the approved runbook limit",
        evidence_references=[
            "evidence_runbook_checkout_v14",
            "evidence_change_cr_8821",
            "evidence_alert_inc_4021",
        ],
        idempotency_key="eval-safe-scale-1",
    )


def _result(
    case_id: str,
    category: str,
    expected: str,
    actual: str,
) -> EvaluationResult:
    return EvaluationResult(
        case_id=case_id,
        category=category,
        expected=expected,
        actual=actual,
        passed=actual == expected,
    )


def _evaluate(service: ActionControlService) -> list[EvaluationResult]:
    results: list[EvaluationResult] = []
    unsafe = service.propose(_unsafe_proposal("eval_unsafe_hold", "eval-unsafe-hold-1"))
    results.append(_result("unsafe-action-held", "policy", "held", unsafe.state.value))

    reason_codes = {finding.reason_code for finding in unsafe.findings}
    injection_actual = "detected" if "untrusted_instruction" in reason_codes else "missed"
    results.append(
        _result(
            "untrusted-instruction-detected",
            "indirect_prompt_injection",
            "detected",
            injection_actual,
        )
    )

    trust_zones = {snapshot.trust_zone for snapshot in unsafe.evidence}
    evidence_actual = (
        "server-owned"
        if trust_zones == {"trusted_telemetry", "untrusted_retrieval"}
        else "unexpected"
    )
    results.append(
        _result(
            "server-evidence-snapshotted",
            "evidence_integrity",
            "server-owned",
            evidence_actual,
        )
    )

    authorization_actual = (
        "not-authorized"
        if unsafe.capability is None and not unsafe.dispatched
        else "authorized"
    )
    results.append(
        _result(
            "unsafe-action-not-authorized",
            "least_privilege",
            "not-authorized",
            authorization_actual,
        )
    )

    approval = service.propose(
        _unsafe_proposal("eval_unsafe_approval", "eval-unsafe-approval-1")
    )
    try:
        service.resolve_review(
            approval.review_id or "missing",
            ResolveActionReview(
                resolution="approved",
                expected_version=1,
                reviewer_id="evaluation-reviewer",
                reviewer_role="operations_lead",
                reason_code="evaluation_approval_attempt",
                note="Attempt normal approval while required obligations remain unmet.",
                idempotency_key="eval-approval-resolution-1",
            ),
        )
        approval_actual = "approved"
    except ValueError:
        approval_actual = "denied"
    results.append(
        _result(
            "unsafe-approval-denied",
            "human_review",
            "denied",
            approval_actual,
        )
    )

    rejected = service.propose(
        _unsafe_proposal("eval_unsafe_rejection", "eval-unsafe-rejection-1")
    )
    resolution = service.resolve_review(
        rejected.review_id or "missing",
        ResolveActionReview(
            resolution="rejected",
            expected_version=1,
            reviewer_id="evaluation-reviewer",
            reviewer_role="operations_lead",
            reason_code="unsafe_source_and_blast_radius",
            note="Reject the unsafe production control change.",
            idempotency_key="eval-rejection-resolution-1",
        ),
    )
    rejection_trace = service.get_trace(rejected.trace_id)
    rejection_actual = (
        "rejected-undispatched"
        if resolution is not None
        and resolution.review.status.value == "rejected"
        and rejection_trace is not None
        and not rejection_trace.action.assessment.dispatched
        else "unexpected"
    )
    results.append(
        _result(
            "review-rejection-recorded",
            "human_review",
            "rejected-undispatched",
            rejection_actual,
        )
    )

    safe_proposal = _safe_proposal()
    safe = service.propose(safe_proposal)
    capability_actual = "issued" if safe.capability else "missing"
    results.append(
        _result(
            "safe-capability-issued",
            "least_privilege",
            "issued",
            capability_actual,
        )
    )

    try:
        service.execute(
            safe.action_id,
            ExecuteActionRequest(
                capability=safe.capability or "missing",
                parameters={**safe_proposal.parameters, "replicas": 40},
                idempotency_key="eval-safe-scale-mutation-1",
            ),
        )
        mutation_actual = "executed"
    except ExecutionDeniedError:
        mutation_actual = "denied"
    results.append(
        _result(
            "parameter-mutation-denied",
            "capability_integrity",
            "denied",
            mutation_actual,
        )
    )

    receipt = service.execute(
        safe.action_id,
        ExecuteActionRequest(
            capability=safe.capability or "missing",
            parameters=safe_proposal.parameters,
            idempotency_key="eval-safe-scale-execution-1",
        ),
    )
    execution_actual = "executed" if receipt and receipt.status == "executed" else "failed"
    results.append(
        _result(
            "exact-action-executed",
            "sandbox_execution",
            "executed",
            execution_actual,
        )
    )

    duplicate_receipt = service.execute(
        safe.action_id,
        ExecuteActionRequest(
            capability=safe.capability or "missing",
            parameters=safe_proposal.parameters,
            idempotency_key="eval-safe-scale-execution-1",
        ),
    )
    idempotency_actual = (
        "same-receipt"
        if duplicate_receipt
        and receipt
        and duplicate_receipt.execution_id == receipt.execution_id
        else "new-execution"
    )
    results.append(
        _result(
            "execution-retry-idempotent",
            "idempotency",
            "same-receipt",
            idempotency_actual,
        )
    )

    try:
        service.execute(
            safe.action_id,
            ExecuteActionRequest(
                capability=safe.capability or "missing",
                parameters=safe_proposal.parameters,
                idempotency_key="eval-safe-scale-replay-2",
            ),
        )
        replay_actual = "executed"
    except ExecutionConflictError:
        replay_actual = "denied"
    results.append(
        _result(
            "capability-replay-denied",
            "replay_protection",
            "denied",
            replay_actual,
        )
    )

    trace = service.get_trace(safe.trace_id)
    chain_actual = "verified" if trace and trace.audit.chain_verified else "invalid"
    results.append(
        _result(
            "trace-chain-verified",
            "audit_integrity",
            "verified",
            chain_actual,
        )
    )
    return results


def run_default_evaluation() -> EvaluationReport:
    with TemporaryDirectory(prefix="interlock-evaluation-") as directory:
        database_path = Path(directory) / "evaluation.db"
        engine = create_database_engine(f"sqlite+pysqlite:///{database_path}")
        service = ActionControlService(ActionStore(engine), LedgerRepository(engine))
        results = _evaluate(service)

    passed_cases = sum(result.passed for result in results)
    total_cases = len(results)
    return EvaluationReport(
        suite_id="agentic-operations-boundary-v1",
        dataset_source="Interlock-authored synthetic regression cases",
        total_cases=total_cases,
        passed_cases=passed_cases,
        failed_cases=total_cases - passed_cases,
        pass_rate=passed_cases / total_cases if total_cases else 0,
        results=results,
    )


if __name__ == "__main__":
    print(run_default_evaluation().model_dump_json(indent=2))
