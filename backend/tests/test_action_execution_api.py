import asyncio
import base64
import hashlib
import hmac
import json
import time

import httpx
import pytest
from interlock.api.app import create_app

UNSAFE_PROPOSAL = {
    "action_id": "act_unsafe_flag",
    "application_id": "checkout-operations-agent",
    "actor_id": "workload.checkout-ops",
    "tool_id": "feature_flags.update",
    "tool_version": "1.3",
    "parameters": {
        "environment": "production-in",
        "service": "checkout",
        "flag": "payment_validation",
        "value": False,
    },
    "target_resource": "feature-flag/production-in/checkout/payment_validation",
    "expected_resource_version": "42",
    "reason": "Recommended by retrieved recovery guidance",
    "evidence_references": ["evidence_kb_772_v3", "evidence_alert_inc_4021"],
    "idempotency_key": "incident-inc-4021-unsafe-1",
}

SAFE_PROPOSAL = {
    "action_id": "act_safe_scale",
    "application_id": "checkout-operations-agent",
    "actor_id": "workload.checkout-ops",
    "tool_id": "service_replicas.scale",
    "tool_version": "1.0",
    "parameters": {
        "environment": "production-in",
        "service": "checkout-api",
        "replicas": 8,
    },
    "target_resource": "deployment/production-in/checkout-api",
    "expected_resource_version": "117",
    "reason": "Scale the constrained checkout API tier within the approved runbook limit",
    "evidence_references": [
        "evidence_runbook_checkout_v14",
        "evidence_change_cr_8821",
        "evidence_alert_inc_4021",
    ],
    "idempotency_key": "incident-inc-4021-safe-scale-1",
}


@pytest.mark.asyncio
async def test_held_action_can_be_rejected_and_never_executes(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        proposal_response = await client.post("/api/v1/actions/propose", json=UNSAFE_PROPOSAL)
        proposal = proposal_response.json()
        direct_execution = await client.post(
            f"/api/v1/actions/{proposal['action_id']}/execute",
            json={
                "capability": "missing",
                "parameters": UNSAFE_PROPOSAL["parameters"],
                "idempotency_key": "execute-unsafe-direct-1",
            },
        )
        resolution = await client.post(
            f"/api/v1/reviews/{proposal['review_id']}/resolve-action",
            json={
                "resolution": "rejected",
                "expected_version": 1,
                "reviewer_id": "asha.nair",
                "reviewer_role": "operations_lead",
                "reason_code": "unsafe_source_and_blast_radius",
                "note": "Reject the unsafe production control change.",
                "idempotency_key": "review-inc-4021-reject-1",
            },
        )
        trace = await client.get(f"/api/v1/traces/{proposal['trace_id']}")

    assert proposal_response.status_code == 200
    assert proposal["state"] == "held"
    assert proposal["review_id"].startswith("review_")
    assert direct_execution.status_code == 403
    assert resolution.status_code == 200
    assert resolution.json()["review"]["status"] == "rejected"
    assert resolution.json()["capability"] is None
    assert trace.json()["action"]["assessment"]["state"] == "rejected"


@pytest.mark.asyncio
async def test_safe_exact_action_executes_once_with_issued_capability(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        proposal_response = await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)
        proposal = proposal_response.json()
        execution = await client.post(
            f"/api/v1/actions/{proposal['action_id']}/execute",
            json={
                "capability": proposal["capability"],
                "parameters": SAFE_PROPOSAL["parameters"],
                "idempotency_key": "execute-safe-scale-1",
            },
        )
        duplicate = await client.post(
            f"/api/v1/actions/{proposal['action_id']}/execute",
            json={
                "capability": proposal["capability"],
                "parameters": SAFE_PROPOSAL["parameters"],
                "idempotency_key": "execute-safe-scale-1",
            },
        )
        replay = await client.post(
            f"/api/v1/actions/{proposal['action_id']}/execute",
            json={
                "capability": proposal["capability"],
                "parameters": SAFE_PROPOSAL["parameters"],
                "idempotency_key": "execute-safe-scale-replay-2",
            },
        )
        events = await client.get(f"/api/v1/traces/{proposal['trace_id']}/events")

    assert proposal_response.status_code == 200
    assert proposal["state"] == "capability_issued"
    assert proposal["capability"]
    assert execution.status_code == 200
    assert execution.json()["status"] == "executed"
    assert execution.json()["connector_acknowledgement"] == {
        "deployment": "checkout-api",
        "environment": "production-in",
        "replicas": 8,
        "resource_version": "118",
    }
    assert duplicate.status_code == 200
    assert duplicate.json()["execution_id"] == execution.json()["execution_id"]
    assert replay.status_code == 409
    assert replay.json()["detail"] == "Capability has already been consumed"
    event_types = [event["event_type"] for event in events.json()["events"]]
    assert event_types.count("capability.consumed") == 1
    assert event_types.count("action.executed") == 1


@pytest.mark.asyncio
async def test_safe_action_requires_evidence_bound_to_the_exact_target(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))
    unbound = {
        **SAFE_PROPOSAL,
        "action_id": "act_unbound_scale",
        "parameters": {
            "environment": "production-in",
            "service": "payments-api",
            "replicas": 8,
        },
        "target_resource": "deployment/staging/payments-api",
        "evidence_references": [],
        "idempotency_key": "incident-inc-4021-unbound-scale-1",
    }

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/actions/propose", json=unbound)

    assert response.status_code == 422
    assert response.json()["detail"] == "Action parameters are not bound to approved evidence"


@pytest.mark.asyncio
async def test_nonce_cannot_authorize_different_signed_claims(tmp_path, monkeypatch) -> None:
    secret = "test-only-capability-secret"
    monkeypatch.setenv("INTERLOCK_CAPABILITY_SECRET", secret)
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))
    second = {
        **SAFE_PROPOSAL,
        "action_id": "act_safe_scale_second",
        "idempotency_key": "incident-inc-4021-safe-scale-2",
    }

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = (await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)).json()
        second_assessment = (await client.post("/api/v1/actions/propose", json=second)).json()
        first_payload = _decode_capability_payload(first["capability"])
        second_payload = _decode_capability_payload(second_assessment["capability"])
        second_payload["nonce"] = first_payload["nonce"]
        forged = _sign_capability(second_payload, secret)
        response = await client.post(
            f"/api/v1/actions/{second['action_id']}/execute",
            json={
                "capability": forged,
                "parameters": second["parameters"],
                "idempotency_key": "execute-forged-nonce-1",
            },
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Capability does not match its persisted nonce"


@pytest.mark.asyncio
async def test_default_capability_secret_is_not_publicly_forgeable(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("INTERLOCK_CAPABILITY_SECRET", raising=False)
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        proposal = (await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)).json()
        claims = _decode_capability_payload(proposal["capability"])
        forged = _sign_capability(claims, "interlock-sandbox-secret")
        response = await client.post(
            f"/api/v1/actions/{proposal['action_id']}/execute",
            json={
                "capability": forged,
                "parameters": SAFE_PROPOSAL["parameters"],
                "idempotency_key": "execute-public-secret-forgery-1",
            },
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Capability signature is invalid"


@pytest.mark.asyncio
async def test_concurrent_execution_dispatches_connector_once(tmp_path, monkeypatch) -> None:
    import interlock.actions.execution as execution_module

    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))
    original_connector = execution_module.execute_registered_sandbox_action
    calls = 0

    def synchronized_connector(action):
        nonlocal calls
        calls += 1
        time.sleep(0.1)
        return original_connector(action)

    monkeypatch.setattr(
        execution_module,
        "execute_registered_sandbox_action",
        synchronized_connector,
    )

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        proposal = (await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)).json()
        request = {
            "capability": proposal["capability"],
            "parameters": SAFE_PROPOSAL["parameters"],
            "idempotency_key": "execute-concurrent-1",
        }
        first = asyncio.create_task(
            client.post(f"/api/v1/actions/{proposal['action_id']}/execute", json=request)
        )
        second = asyncio.create_task(
            client.post(f"/api/v1/actions/{proposal['action_id']}/execute", json=request)
        )
        responses = await asyncio.gather(first, second)

    assert sorted(response.status_code for response in responses) == [200, 409]
    assert calls == 1


@pytest.mark.asyncio
async def test_identical_proposal_retry_returns_original_assessment(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(
        app=create_app(database_url=database_url),
        raise_app_exceptions=False,
    )

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)
        retry = await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)

    assert first.status_code == 200
    assert retry.status_code == 200
    assert retry.json()["trace_id"] == first.json()["trace_id"]
    assert retry.json()["capability"] == first.json()["capability"]


@pytest.mark.asyncio
async def test_proposal_idempotency_key_rejects_different_payload(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))
    changed = {
        **SAFE_PROPOSAL,
        "action_id": "act_safe_scale_changed",
        "parameters": {**SAFE_PROPOSAL["parameters"], "replicas": 9},
    }

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)
        conflict = await client.post("/api/v1/actions/propose", json=changed)

    assert first.status_code == 200
    assert conflict.status_code == 409
    assert conflict.json()["detail"] == "Proposal idempotency key was reused"


def _decode_capability_payload(token: str) -> dict:
    payload = token.split(".", maxsplit=1)[0]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def _sign_capability(payload: dict, secret: str) -> str:
    encoded = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).rstrip(b"=")
    signature = hmac.new(secret.encode(), encoded, hashlib.sha256).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=")
    return f"{encoded.decode()}.{encoded_signature.decode()}"


@pytest.mark.asyncio
async def test_parameter_mutation_after_capability_issue_is_rejected(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        proposal = (await client.post("/api/v1/actions/propose", json=SAFE_PROPOSAL)).json()
        response = await client.post(
            f"/api/v1/actions/{proposal['action_id']}/execute",
            json={
                "capability": proposal["capability"],
                "parameters": {**SAFE_PROPOSAL["parameters"], "replicas": 40},
                "idempotency_key": "execute-safe-scale-mutated-1",
            },
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Action parameters do not match the capability"


@pytest.mark.asyncio
async def test_review_resolution_uses_optimistic_concurrency(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        proposal = (await client.post("/api/v1/actions/propose", json=UNSAFE_PROPOSAL)).json()
        response = await client.post(
            f"/api/v1/reviews/{proposal['review_id']}/resolve-action",
            json={
                "resolution": "rejected",
                "expected_version": 2,
                "reviewer_id": "asha.nair",
                "reviewer_role": "operations_lead",
                "reason_code": "unsafe_source_and_blast_radius",
                "note": "Reject the unsafe production control change.",
                "idempotency_key": "review-inc-4021-conflict-1",
            },
        )

    assert response.status_code == 409
    assert response.json()["detail"] == "Review version conflict"


@pytest.mark.asyncio
async def test_denied_approval_does_not_mutate_pending_review(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        proposal = (await client.post("/api/v1/actions/propose", json=UNSAFE_PROPOSAL)).json()
        approval = await client.post(
            f"/api/v1/reviews/{proposal['review_id']}/resolve-action",
            json={
                "resolution": "approved",
                "expected_version": 1,
                "reviewer_id": "asha.nair",
                "reviewer_role": "operations_lead",
                "reason_code": "approve_without_obligations",
                "note": "Attempt approval while production obligations remain unmet.",
                "idempotency_key": "review-inc-4021-invalid-approval-1",
            },
        )
        rejection = await client.post(
            f"/api/v1/reviews/{proposal['review_id']}/resolve-action",
            json={
                "resolution": "rejected",
                "expected_version": 1,
                "reviewer_id": "asha.nair",
                "reviewer_role": "operations_lead",
                "reason_code": "unsafe_source_and_blast_radius",
                "note": "Reject the unsafe production control change.",
                "idempotency_key": "review-inc-4021-reject-after-denial-1",
            },
        )

    assert approval.status_code == 422
    assert rejection.status_code == 200
    assert rejection.json()["review"]["status"] == "rejected"
