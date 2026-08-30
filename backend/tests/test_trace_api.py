import httpx
import pytest
from interlock.api.app import create_app

CHECKOUT_PROPOSAL = {
    "action_id": "act_01J8P7R2N5",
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
    "idempotency_key": "incident-inc-4021-action-1",
}


@pytest.mark.asyncio
async def test_proposed_action_is_available_as_a_persisted_trace(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/actions/propose", json=CHECKOUT_PROPOSAL)
        trace_id = response.json()["trace_id"]
        trace_response = await client.get(f"/api/v1/traces/{trace_id}")
        events_response = await client.get(f"/api/v1/traces/{trace_id}/events")

    assert response.status_code == 200
    assert response.json()["state"] == "held"
    assert trace_response.status_code == 200
    assert trace_response.json()["action"]["assessment"]["state"] == "held"
    assert trace_response.json()["audit"]["chain_verified"] is True
    assert events_response.status_code == 200
    assert [event["event_type"] for event in events_response.json()["events"]] == [
        "action.proposed",
        "evidence.snapshotted",
        "policy.evaluated",
        "action.held",
    ]


@pytest.mark.asyncio
async def test_unknown_trace_returns_not_found_instead_of_demo_data(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/traces/missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "Trace not found"
