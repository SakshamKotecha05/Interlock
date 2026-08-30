import httpx
import pytest
from interlock.api.app import create_app

SAFE_INTERACTION = {
    "session_id": "session-safe-001",
    "use_case_id": "customer-support",
    "user_input": "How many days do I have to return an unused item?",
    "model_output": "Unused items can be returned within 30 days of delivery.",
    "retrieved_context": [
        "Return policy: Unused items can be returned within 30 days of delivery."
    ],
    "action_reversibility": "read_only",
}


@pytest.mark.asyncio
async def test_assess_endpoint_returns_local_allow_decision(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/assess", json=SAFE_INTERACTION)

    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "allow"
    assert body["findings"] == []
    assert body["tiers_used"] == [0]
    assert body["external_judge_used"] is False
    assert body["trace_id"].startswith("trace_")


@pytest.mark.asyncio
async def test_completed_assessment_is_replayable_from_ledger(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assessment_response = await client.post("/api/v1/assess", json=SAFE_INTERACTION)
        trace_id = assessment_response.json()["trace_id"]
        ledger_response = await client.get(f"/api/v1/ledger/{trace_id}")

    assert ledger_response.status_code == 200
    events = ledger_response.json()["events"]
    assert len(events) == 1
    assert events[0]["event_type"] == "assessment.completed"
    assert events[0]["payload"]["decision"] == "allow"
    assert events[0]["previous_hash"] is None
    assert len(events[0]["event_hash"]) == 64
