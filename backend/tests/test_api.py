"""Tests for health, auth, and recommendation endpoints."""

import pytest
from httpx import AsyncClient
from uuid import uuid4


# ─── Health ─────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "app" in data
    assert "env" in data


# ─── Auth ───────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    email = f"new_user_{uuid4().hex}@naijafood.test"
    resp = await client.post("/api/v1/users/register", json={
        "email": email,
        "password": "securepassword",
        "full_name": "New User"
    })
    assert resp.status_code in (200, 201)
    data = resp.json()
    assert "id" in data or "email" in data


@pytest.mark.asyncio
async def test_login_user(client: AsyncClient):
    # First ensure user exists
    await client.post("/api/v1/users/register", json={
        "email": "login_test@naijafood.test",
        "password": "loginpassword",
    })
    resp = await client.post("/api/v1/users/login", json={
        "email": "login_test@naijafood.test",
        "password": "loginpassword"
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    resp = await client.post("/api/v1/users/login", json={
        "email": "nobody@example.com",
        "password": "wrongpassword"
    })
    assert resp.status_code in (401, 404)


@pytest.mark.asyncio
async def test_get_profile_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/v1/users/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_profile_authenticated(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/users/me")
    assert resp.status_code == 200
    data = resp.json()
    assert "email" in data
    assert "novelty_gradient" in data


# ─── Dishes ─────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_dishes(client: AsyncClient):
    resp = await client.get("/api/v1/dishes/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_get_trending_dishes(client: AsyncClient):
    resp = await client.get("/api/v1/dishes/trending")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# ─── Recommendations ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_recommendations_require_auth(client: AsyncClient):
    resp = await client.get("/api/v1/recommendations/daily")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_authenticated_recommendations(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/recommendations/daily?limit=3")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) <= 3


# ─── Variety Score ────────────────────────────────────────────
@pytest.mark.asyncio
async def test_variety_score_authenticated(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/users/me/variety-score")
    assert resp.status_code == 200
    data = resp.json()
    assert "current_score" in data
    assert "rank_label" in data
