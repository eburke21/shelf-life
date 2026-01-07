import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_health_no_auth(client: AsyncClient):
    """Health endpoint should be accessible without auth."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_health_with_wrong_token(client: AsyncClient):
    """Health endpoint should still work even with a wrong token."""
    response = await client.get("/api/v1/health", headers={"Authorization": "Bearer wrong-token"})
    assert response.status_code == 200


async def test_books_valid_token(client: AsyncClient):
    """Books endpoint should return 200 with valid token."""
    response = await client.get(
        "/api/v1/books",
        headers={"Authorization": f"Bearer {settings.shelflife_api_token}"},
    )
    assert response.status_code == 200
    assert response.json() == {"books": [], "total": 0}


async def test_books_no_auth(client: AsyncClient):
    """Books endpoint should return 401 without auth header."""
    response = await client.get("/api/v1/books")
    assert response.status_code == 401


async def test_books_wrong_token(client: AsyncClient):
    """Books endpoint should return 401 with wrong token."""
    response = await client.get("/api/v1/books", headers={"Authorization": "Bearer wrong-token"})
    assert response.status_code == 401


async def test_books_malformed_auth(client: AsyncClient):
    """Books endpoint should return 401 with malformed auth header."""
    response = await client.get("/api/v1/books", headers={"Authorization": "NotBearer sometoken"})
    assert response.status_code == 401
