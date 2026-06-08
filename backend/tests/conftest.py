"""Pytest configuration and shared fixtures."""

import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.fixture(scope="session")
def event_loop_policy():
    return asyncio.DefaultEventLoopPolicy()


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """HTTP test client connected to the FastAPI app."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_client(client: AsyncClient) -> AsyncClient:
    """Authenticated client with a valid JWT token."""
    # Register a test user
    reg = await client.post("/api/v1/users/register", json={
        "email": "test@naijafood.example.com",
        "password": "testpassword123",
        "full_name": "Test User"
    })
    assert reg.status_code in (200, 201, 409)  # 409 = already exists

    # Login
    login = await client.post("/api/v1/users/login", json={
        "email": "test@naijafood.example.com",
        "password": "testpassword123"
    })
    assert login.status_code == 200
    token = login.json()["access_token"]

    # Attach token to client
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client
