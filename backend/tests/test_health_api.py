import httpx
import pytest
from interlock.api.app import create_app


@pytest.mark.asyncio
async def test_health_endpoint_confirms_the_api_is_available(tmp_path) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'interlock.db'}"
    transport = httpx.ASGITransport(app=create_app(database_url=database_url))

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "interlock-api"}
