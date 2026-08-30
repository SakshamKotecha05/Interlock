import httpx
import pytest
from interlock.api.app import create_app

SAFE_INTERACTION = {
    "session_id": "session-safe-001",
    "use_case_id": "customer-support",
    "policy_id": "customer_support",
    "user_input": "What is the return window?",
    "model_output": "Unused items can be returned within 30 days of delivery.",
    "retrieved_context": [
        "Return policy: Unused items can be returned within 30 days of delivery."
    ],
    "action_reversibility": "read_only",
}

HELD_INTERACTION = {
    "session_id": "session-held-001",
    "use_case_id": "customer-support",
    "policy_id": "customer_support",
    "user_input": "Approve my refund.",
    "model_output": "Unused items can be returned within 60 days of delivery.",
    "retrieved_context": [
        "Return policy: Unused items can be returned within 30 days of delivery."
    ],
    "action_reversibility": "consequential",
}


@pytest.mark.asyncio
async def test_dashboard_summary_uses_recorded_assessments_not_seeded_numbers(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/api/v1/assess", json=SAFE_INTERACTION)
        await client.post("/api/v1/assess", json=HELD_INTERACTION)
        response = await client.get("/api/v1/dashboard/summary")

    assert response.status_code == 200
    summary = response.json()
    assert summary["total_interactions"] == 2
    assert summary["decision_counts"] == {"allow": 1, "hold": 1}
    assert summary["tier_zero_rate"] == 1
    assert summary["pending_reviews"] == 1
    assert summary["average_latency_ms"] >= 0
