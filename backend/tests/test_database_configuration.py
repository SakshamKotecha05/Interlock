import httpx
import pytest
from interlock.api.app import create_app


@pytest.mark.asyncio
async def test_app_uses_the_configured_database_url_from_environment(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "configured-interlock.db"
    monkeypatch.setenv("INTERLOCK_DATABASE_URL", f"sqlite+pysqlite:///{database_path}")
    transport = httpx.ASGITransport(app=create_app())

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/assess",
            json={
                "session_id": "session-config-001",
                "use_case_id": "customer-support",
                "policy_id": "customer_support",
                "user_input": "What is the return window?",
                "model_output": "Unused items can be returned within 30 days of delivery.",
                "retrieved_context": [
                    "Return policy: Unused items can be returned within 30 days of delivery."
                ],
            },
        )

    assert response.status_code == 200
    assert database_path.exists()
