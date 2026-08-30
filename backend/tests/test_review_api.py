import httpx
import pytest
from interlock.api.app import create_app

HELD_INTERACTION = {
    "session_id": "session-review-001",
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
async def test_held_interaction_creates_and_resolves_a_human_review_task(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assessment_response = await client.post("/api/v1/assess", json=HELD_INTERACTION)
        assessment = assessment_response.json()
        queue_response = await client.get("/api/v1/reviews?status=pending")
        task = queue_response.json()["tasks"][0]
        resolution_response = await client.post(
            f"/api/v1/reviews/{task['review_id']}/resolve",
            json={
                "resolution": "released",
                "reviewer_id": "anita.reviewer",
                "note": "Verified against the current policy document.",
            },
        )
        ledger_response = await client.get(f"/api/v1/ledger/{assessment['trace_id']}")

    assert assessment_response.status_code == 200
    assert assessment["decision"] == "hold"
    assert assessment["review_task_id"] == task["review_id"]
    assert queue_response.status_code == 200
    assert task["status"] == "pending"
    assert resolution_response.status_code == 200
    assert resolution_response.json()["status"] == "released"
    assert [event["event_type"] for event in ledger_response.json()["events"]] == [
        "assessment.completed",
        "review.opened",
        "review.resolved",
    ]
